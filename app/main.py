from __future__ import annotations

import asyncio
import secrets
import tempfile
import time
import uuid
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from starlette.background import BackgroundTask

from app.config import CATEGORIES, get_settings
from app.database import (
    analytics,
    delete_receipt,
    export_database,
    get_shop_aliases,
    get_receipt,
    import_database,
    initialize_database,
    insert_receipt,
    list_shops,
    list_receipts,
)
from app.maintenance import cleanup_images
from app.receipts import InvalidReceiptImageError, SaveDraft, extract_receipt, validate_save_draft
from app.shops import normalize_shop

APP_DIR = Path(__file__).resolve().parent
MAX_DATABASE_IMPORT_BYTES = 100 * 1024 * 1024
templates = Jinja2Templates(directory=str(APP_DIR / "templates"))
drafts: dict[str, tuple[bytes, dict, float]] = {}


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
                scheme, encoded = authorization.split(" ", 1)
                import base64

                username, supplied_pin = base64.b64decode(encoded).decode("utf-8").split(":", 1)
            except (ValueError, UnicodeDecodeError):
                return Response(
                    status_code=401,
                    headers={"WWW-Authenticate": 'Basic realm="Beleg-Tracker"'},
                )
            if scheme.lower() != "basic" or username != "receipt" or not secrets.compare_digest(supplied_pin, pin):
                return Response(
                    status_code=401,
                    headers={"WWW-Authenticate": 'Basic realm="Beleg-Tracker"'},
                )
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
        await asyncio.sleep(5 * 60)
        _purge_expired_drafts()
        if time.monotonic() - last_cleanup < 24 * 60 * 60:
            continue
        settings = get_settings()
        await asyncio.to_thread(
            cleanup_images,
            settings.database_path,
            settings.receipts_dir,
            settings.image_retention_days,
        )
        last_cleanup = time.monotonic()


app = FastAPI(title="Einkaufsbeleg-Tracker", lifespan=lifespan)
app.add_middleware(PinAuthMiddleware)
app.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"categories": CATEGORIES},
    )


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.post("/api/drafts")
async def create_draft(
    files: list[UploadFile] | None = File(default=None),
    file: UploadFile | None = File(default=None),
):
    _purge_expired_drafts()
    settings = get_settings()
    uploads = list(files or [])
    if file is not None:
        uploads.append(file)
    if not uploads:
        raise HTTPException(status_code=400, detail="Bitte mindestens eine Belegdatei auswählen.")
    if len(uploads) > 10:
        raise HTTPException(status_code=413, detail="Es können höchstens 10 Dateien pro Beleg hochgeladen werden.")

    image_bytes: list[tuple[bytes, str]] = []
    total_size = 0
    for upload in uploads:
        extension = Path(upload.filename or "").suffix.lower()
        if extension not in {".jpg", ".jpeg", ".png", ".pdf"}:
            raise HTTPException(status_code=415, detail="Erlaubt sind JPG-, PNG- und PDF-Dateien.")
        media_type = {
            ".pdf": "application/pdf",
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
        }[extension]
        if upload.content_type and upload.content_type not in {
            media_type,
            "application/octet-stream",
        }:
            raise HTTPException(status_code=415, detail="Dateiendung und Dateityp stimmen nicht überein.")
        data = await upload.read(settings.max_upload_bytes - total_size + 1)
        total_size += len(data)
        if total_size > settings.max_upload_bytes:
            raise HTTPException(status_code=413, detail="Die Belegdateien sind zusammen zu groß.")
        image_bytes.append((data, media_type))
    if any(not data for data, _ in image_bytes):
        raise HTTPException(status_code=400, detail="Eine Belegdatei ist leer.")
    try:
        compressed, extracted = await asyncio.to_thread(extract_receipt, image_bytes, settings)
    except InvalidReceiptImageError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(status_code=502, detail="Der Beleg konnte nicht durch den Auswertungsdienst gelesen werden.") from error
    shop_raw = extracted.get("shop_raw")
    if shop_raw:
        extracted["shop"] = normalize_shop(shop_raw, get_shop_aliases(settings.database_path))
    draft_id = uuid.uuid4().hex
    expires = time.monotonic() + settings.draft_ttl_minutes * 60
    drafts[draft_id] = (compressed, extracted, expires)
    return {
        "draft_id": draft_id,
        **{key: value for key, value in extracted.items() if key != "shop_raw"},
    }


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
    compressed = draft[0]
    settings = get_settings()
    settings.receipts_dir.mkdir(parents=True, exist_ok=True)
    image_path = settings.receipts_dir / f"{uuid.uuid4().hex}.jpg"
    try:
        image_path.write_bytes(compressed)
        receipt_id = insert_receipt(
            validated["shop"],
            validated["receipt_date"],
            validated["items"],
            str(image_path),
            settings.database_path,
            shop_alias=(
                draft[1]["shop_raw"]
                if draft[1].get("shop_raw")
                and normalize_shop(
                    draft[1]["shop_raw"], get_shop_aliases(settings.database_path)
                )
                != validated["shop"]
                else None
            ),
        )
    except Exception:
        image_path.unlink(missing_ok=True)
        raise
    drafts.pop(draft_id, None)
    receipt = get_receipt(receipt_id, settings.database_path)
    return {"receipt_id": receipt_id, "total": receipt["total"]}


@app.post("/api/receipts/manual")
async def create_manual_receipt(payload: SaveDraft):
    try:
        validated = validate_save_draft(payload)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    settings = get_settings()
    receipt_id = insert_receipt(
        validated["shop"],
        validated["receipt_date"],
        validated["items"],
        None,
        settings.database_path,
    )
    receipt = get_receipt(receipt_id, settings.database_path)
    return {"receipt_id": receipt_id, "total": receipt["total"]}


@app.delete("/api/drafts/{draft_id}")
async def cancel_draft(draft_id: str):
    drafts.pop(draft_id, None)
    return {"cancelled": True}


@app.get("/api/receipts")
async def receipts():
    settings = get_settings()
    return list_receipts(settings.database_path)


@app.get("/api/shops")
async def shops():
    return list_shops(get_settings().database_path)


@app.get("/api/database/export")
async def download_database():
    settings = get_settings()
    temporary = tempfile.NamedTemporaryFile(prefix="receipt-export-", suffix=".sqlite3", delete=False)
    export_path = Path(temporary.name)
    temporary.close()
    try:
        await asyncio.to_thread(export_database, export_path, settings.database_path)
    except Exception:
        export_path.unlink(missing_ok=True)
        raise
    return FileResponse(
        export_path,
        media_type="application/vnd.sqlite3",
        filename=f"receipt-kompass-{date.today().isoformat()}.sqlite3",
        background=BackgroundTask(export_path.unlink, missing_ok=True),
    )


@app.post("/api/database/import")
async def upload_database(file: UploadFile = File(...)):
    filename = (file.filename or "").lower()
    if not filename.endswith((".sqlite", ".sqlite3", ".db")):
        raise HTTPException(status_code=415, detail="Bitte eine SQLite-Datenbankdatei auswählen.")
    database_bytes = await file.read(MAX_DATABASE_IMPORT_BYTES + 1)
    if len(database_bytes) > MAX_DATABASE_IMPORT_BYTES:
        raise HTTPException(status_code=413, detail="Die Datenbankdatei ist größer als 100 MB.")
    if not database_bytes:
        raise HTTPException(status_code=400, detail="Die Datenbankdatei ist leer.")
    settings = get_settings()
    try:
        backup_path = await asyncio.to_thread(
            import_database,
            database_bytes,
            settings.database_path,
            settings.backups_dir,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(status_code=500, detail="Die Datenbank konnte nicht importiert werden.") from error
    drafts.clear()
    return {"imported": True, "backup_file": backup_path.name}


@app.get("/api/receipts/{receipt_id}")
async def receipt_detail(receipt_id: int):
    result = get_receipt(receipt_id, get_settings().database_path)
    if result is None:
        raise HTTPException(status_code=404, detail="Beleg nicht gefunden.")
    result["image_available"] = bool(result.pop("image_file_path"))
    return result


@app.get("/api/receipts/{receipt_id}/image")
async def receipt_image(receipt_id: int):
    receipt = get_receipt(receipt_id, get_settings().database_path)
    if receipt is None or not receipt["image_file_path"]:
        raise HTTPException(status_code=404, detail="Kein Belegbild vorhanden.")
    settings = get_settings()
    path = Path(receipt["image_file_path"]).resolve()
    if path.parent != settings.receipts_dir.resolve() or not path.is_file():
        raise HTTPException(status_code=404, detail="Belegbild nicht gefunden.")
    return FileResponse(path, media_type="image/jpeg")


@app.delete("/api/receipts/{receipt_id}")
async def remove_receipt(receipt_id: int):
    settings = get_settings()
    image_path = delete_receipt(receipt_id, settings.database_path)
    if image_path is None:
        raise HTTPException(status_code=404, detail="Beleg nicht gefunden.")
    path = Path(image_path).resolve()
    if path.parent == settings.receipts_dir.resolve():
        path.unlink(missing_ok=True)
    return {"deleted": True}


@app.get("/api/analytics")
async def get_analytics(months: int = 3):
    if not 1 <= months <= 12:
        raise HTTPException(status_code=422, detail="months muss zwischen 1 und 12 liegen.")
    return analytics(months, get_settings().database_path)


@app.get("/favicon.ico")
async def favicon():
    return Response(status_code=204)
