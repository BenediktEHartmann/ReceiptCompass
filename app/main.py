from __future__ import annotations

import asyncio
import secrets
import tempfile
import time
import uuid
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, ConfigDict, Field, field_validator
from starlette.background import BackgroundTask
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.config import get_settings
from app.database import (
    add_category, analytics, category_analytics, delete_category, delete_expense,
    export_database, get_expense, import_database, initialize_database, insert_expense,
    list_categories, list_expenses, update_category, update_expense,
)
from app.maintenance import cleanup_images
from app.receipts import InvalidReceiptImageError, SaveDraft, extract_receipt, validate_save_draft
from app.shops import normalize_recipient, service_for_recipient

APP_DIR = Path(__file__).resolve().parent
MAX_DATABASE_IMPORT_BYTES = 100 * 1024 * 1024
templates = Jinja2Templates(directory=str(APP_DIR / "templates"))
drafts: dict[str, tuple[bytes, dict, float]] = {}


class CategoryPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=80)
    color: str
    monthly_budget: float | None = Field(default=None, ge=0, allow_inf_nan=False)

    @field_validator("color")
    @classmethod
    def valid_hex(cls, value: str) -> str:
        import re
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
            raise ValueError("Die Farbe muss ein Hex-Farbcode im Format #RRGGBB sein.")
        return value.upper()

    @field_validator("name")
    @classmethod
    def nonempty_name(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Der Kategoriename darf nicht leer sein.")
        return value.strip()


def _purge_expired_drafts() -> None:
    now = time.monotonic()
    for draft_id, (_, _, expires) in list(drafts.items()):
        if expires <= now:
            drafts.pop(draft_id, None)


class PinAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        pin = get_settings().app_pin
        if pin:
            authorization = request.headers.get("authorization", "")
            try:
                import base64
                scheme, encoded = authorization.split(" ", 1)
                username, supplied_pin = base64.b64decode(encoded, validate=True).decode("utf-8").split(":", 1)
            except (ValueError, UnicodeDecodeError):
                return Response(status_code=401, headers={"WWW-Authenticate": 'Basic realm="Ausgaben-Tracker"'})
            if scheme.lower() != "basic" or username != "receipt" or not secrets.compare_digest(supplied_pin, pin):
                return Response(status_code=401, headers={"WWW-Authenticate": 'Basic realm="Ausgaben-Tracker"'})
        return await call_next(request)


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    initialize_database(settings.database_path)
    task = asyncio.create_task(_maintenance_loop())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


async def _maintenance_loop() -> None:
    last_cleanup = time.monotonic()
    while True:
        await asyncio.sleep(60)
        _purge_expired_drafts()
        if time.monotonic() - last_cleanup >= 24 * 60 * 60:
            settings = get_settings()
            await asyncio.to_thread(cleanup_images, settings.database_path, settings.receipts_dir, settings.image_retention_days)
            last_cleanup = time.monotonic()


app = FastAPI(title="Self-Hosted Beleg- und Ausgaben-Tracker", lifespan=lifespan)
app.add_middleware(PinAuthMiddleware)
app.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(request=request, name="index.html", context={})


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.get("/api/categories")
async def categories():
    return list_categories(get_settings().database_path)


@app.post("/api/categories")
async def create_category(payload: CategoryPayload):
    try:
        return add_category(payload.name, payload.color, payload.monthly_budget, get_settings().database_path)
    except Exception as error:
        if "UNIQUE constraint failed" in str(error):
            raise HTTPException(status_code=409, detail="Eine Kategorie mit diesem Namen existiert bereits.") from error
        raise


@app.put("/api/categories/{category_id}")
async def edit_category(category_id: int, payload: CategoryPayload):
    try:
        updated = update_category(category_id, payload.name, payload.color, payload.monthly_budget, get_settings().database_path)
    except Exception as error:
        if "UNIQUE constraint failed" in str(error):
            raise HTTPException(status_code=409, detail="Eine Kategorie mit diesem Namen existiert bereits.") from error
        raise
    if updated is None:
        raise HTTPException(status_code=404, detail="Kategorie nicht gefunden.")
    return updated


@app.delete("/api/categories/{category_id}")
async def remove_category(category_id: int, uncategorize: bool = False):
    outcome = delete_category(category_id, uncategorize, get_settings().database_path)
    if outcome == "in_use":
        raise HTTPException(status_code=409, detail="Diese Kategorie enthält Ausgaben. Explizit auf Unkategorisiert setzen?")
    if outcome == "missing":
        raise HTTPException(status_code=404, detail="Kategorie nicht gefunden.")
    return {"deleted": True}


@app.post("/api/drafts")
async def create_draft(files: list[UploadFile] | None = File(default=None), file: UploadFile | None = File(default=None)):
    _purge_expired_drafts()
    settings = get_settings()
    uploads = list(files or [])
    if file is not None:
        uploads.append(file)
    if not uploads:
        raise HTTPException(status_code=400, detail="Bitte mindestens ein Belegfoto auswählen.")
    if len(uploads) > 10:
        raise HTTPException(status_code=413, detail="Es können höchstens 10 Bildseiten hochgeladen werden.")
    image_bytes: list[tuple[bytes, str]] = []
    total_size = 0
    for upload in uploads:
        extension = Path(upload.filename or "").suffix.lower()
        allowed = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".pdf": "application/pdf"}
        if extension not in allowed:
            raise HTTPException(status_code=415, detail="Erlaubt sind JPG-, PNG-, WEBP- und PDF-Dateien.")
        media_type = allowed[extension]
        if upload.content_type and upload.content_type not in {media_type, "application/octet-stream"}:
            raise HTTPException(status_code=415, detail="Dateiendung und Dateityp stimmen nicht überein.")
        data = await upload.read(settings.max_upload_bytes - total_size + 1)
        total_size += len(data)
        if total_size > settings.max_upload_bytes:
            raise HTTPException(status_code=413, detail="Die Belegdatei ist zu groß.")
        if not data:
            raise HTTPException(status_code=400, detail="Eine Belegdatei ist leer.")
        image_bytes.append((data, media_type))
    try:
        compressed, extracted = await asyncio.to_thread(extract_receipt, image_bytes, settings)
    except InvalidReceiptImageError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except Exception as error:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=502, detail="Der Beleg konnte nicht ausgewertet werden.") from error
    recipient = normalize_recipient(extracted["recipient_raw"])
    extracted["recipient"] = recipient
    extracted["service"] = service_for_recipient(recipient) or extracted["suggested_service"]
    draft_id = uuid.uuid4().hex
    drafts[draft_id] = (compressed, extracted, time.monotonic() + settings.draft_ttl_minutes * 60)
    return {"draft_id": draft_id, "recipient": recipient, "date": extracted["date"],
            "cost": extracted["total_cost"], "service": extracted["service"]}


@app.post("/api/drafts/{draft_id}/confirm")
async def confirm_draft(draft_id: str, payload: SaveDraft):
    _purge_expired_drafts()
    draft = drafts.get(draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="Der Entwurf ist abgelaufen oder wurde abgebrochen.")
    try:
        validated = validate_save_draft(payload)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    settings = get_settings()
    settings.receipts_dir.mkdir(parents=True, exist_ok=True)
    image_path = settings.receipts_dir / f"{uuid.uuid4().hex}.jpg"
    try:
        image_path.write_bytes(draft[0])
        expense_id = insert_expense(**validated, image_file_path=str(image_path), database_path=settings.database_path)
    except Exception as error:
        image_path.unlink(missing_ok=True)
        if "FOREIGN KEY constraint failed" in str(error):
            raise HTTPException(status_code=422, detail="Die ausgewählte Kategorie ist nicht vorhanden.") from error
        raise
    drafts.pop(draft_id, None)
    return {"expense_id": expense_id}


@app.delete("/api/drafts/{draft_id}")
async def cancel_draft(draft_id: str):
    drafts.pop(draft_id, None)
    return {"cancelled": True}


@app.post("/api/expenses")
async def create_expense(payload: SaveDraft):
    try:
        validated = validate_save_draft(payload)
        expense_id = insert_expense(**validated, database_path=get_settings().database_path)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except Exception as error:
        if "FOREIGN KEY constraint failed" in str(error):
            raise HTTPException(status_code=422, detail="Die ausgewählte Kategorie ist nicht vorhanden.") from error
        raise
    return {"expense_id": expense_id}


@app.get("/api/service-suggestion")
async def service_suggestion(recipient: str):
    normalized = normalize_recipient(recipient)
    return {"recipient": normalized, "service": service_for_recipient(normalized)}


@app.get("/api/expenses")
async def expenses():
    return list_expenses(get_settings().database_path)


@app.get("/api/expenses/{expense_id}")
async def expense_detail(expense_id: int):
    result = get_expense(expense_id, get_settings().database_path)
    if result is None:
        raise HTTPException(status_code=404, detail="Ausgabe nicht gefunden.")
    result["image_available"] = bool(result.pop("image_file_path"))
    return result


@app.put("/api/expenses/{expense_id}")
async def edit_expense(expense_id: int, payload: SaveDraft):
    try:
        values = validate_save_draft(payload)
        updated = update_expense(expense_id, **values, database_path=get_settings().database_path)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except Exception as error:
        if "FOREIGN KEY constraint failed" in str(error):
            raise HTTPException(status_code=422, detail="Die ausgewählte Kategorie ist nicht vorhanden.") from error
        raise
    if not updated:
        raise HTTPException(status_code=404, detail="Ausgabe nicht gefunden.")
    return {"updated": True}


@app.delete("/api/expenses/{expense_id}")
async def remove_expense(expense_id: int):
    settings = get_settings()
    image_path = delete_expense(expense_id, settings.database_path)
    if image_path is None:
        raise HTTPException(status_code=404, detail="Ausgabe nicht gefunden.")
    path = Path(image_path).resolve()
    if path.parent == settings.receipts_dir.resolve():
        path.unlink(missing_ok=True)
    return {"deleted": True}


@app.get("/api/expenses/{expense_id}/image")
async def expense_image(expense_id: int):
    expense = get_expense(expense_id, get_settings().database_path)
    if expense is None or not expense["image_file_path"]:
        raise HTTPException(status_code=404, detail="Kein Belegbild vorhanden.")
    settings = get_settings()
    path = Path(expense["image_file_path"]).resolve()
    if path.parent != settings.receipts_dir.resolve() or not path.is_file():
        raise HTTPException(status_code=404, detail="Belegbild nicht gefunden.")
    return FileResponse(path, media_type="image/jpeg")


@app.get("/api/analytics")
async def get_analytics(period: str = "months", months: int = Query(default=3, ge=1, le=12),
                       year: int | None = Query(default=None, ge=1900, le=2200),
                       month: int | None = Query(default=None, ge=1, le=12)):
    try:
        return analytics(period, months, year, month, get_settings().database_path)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.get("/api/categories/{category_id}/analytics")
async def get_category_analytics(category_id: int, period: str = "months",
                                 months: int = Query(default=3, ge=1, le=12),
                                 year: int | None = Query(default=None, ge=1900, le=2200),
                                 month: int | None = Query(default=None, ge=1, le=12)):
    try:
        result = category_analytics(category_id, period, months, year, month, get_settings().database_path)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    if result is None:
        raise HTTPException(status_code=404, detail="Kategorie nicht gefunden.")
    return result


@app.get("/api/database/export")
async def download_database():
    settings = get_settings()
    with tempfile.NamedTemporaryFile(prefix="expenses-export-", suffix=".sqlite3", delete=False) as temporary:
        export_path = Path(temporary.name)
    try:
        await asyncio.to_thread(export_database, export_path, settings.database_path)
    except Exception:
        export_path.unlink(missing_ok=True)
        raise
    return FileResponse(export_path, media_type="application/vnd.sqlite3",
                        filename=f"ausgaben-{date.today().isoformat()}.sqlite3",
                        background=BackgroundTask(export_path.unlink, missing_ok=True))


@app.post("/api/database/import")
async def upload_database(file: UploadFile = File(...)):
    if not (file.filename or "").lower().endswith((".sqlite", ".sqlite3", ".db")):
        raise HTTPException(status_code=415, detail="Bitte eine SQLite-Datenbankdatei auswählen.")
    database_bytes = await file.read(MAX_DATABASE_IMPORT_BYTES + 1)
    if len(database_bytes) > MAX_DATABASE_IMPORT_BYTES:
        raise HTTPException(status_code=413, detail="Die Datenbankdatei ist größer als 100 MB.")
    settings = get_settings()
    try:
        backup_path = await asyncio.to_thread(import_database, database_bytes, settings.database_path, settings.backups_dir)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(status_code=500, detail="Die Datenbank konnte nicht importiert werden.") from error
    drafts.clear()
    return {"imported": True, "backup_file": backup_path.name}


@app.get("/favicon.ico")
async def favicon():
    return Response(status_code=204)
