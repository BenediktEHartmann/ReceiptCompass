from __future__ import annotations

import io
import json
import math
from datetime import date
from typing import Sequence

from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel, ConfigDict, Field

from app.config import Settings


class ReceiptExtraction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    recipient_raw: str = Field(min_length=1, max_length=200)
    date: date | None
    total_cost: float
    suggested_service: str = Field(min_length=1, max_length=200)


class SaveDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")
    recipient: str = Field(min_length=1, max_length=160)
    service: str = Field(min_length=1, max_length=200)
    date: date
    cost: float
    category_id: int | None = None


def compress_image(image_bytes: bytes) -> bytes:
    try:
        with Image.open(io.BytesIO(image_bytes)) as source:
            image = ImageOps.exif_transpose(source)
            image.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
            if image.mode != "RGB":
                if "A" in image.getbands():
                    background = Image.new("RGB", image.size, "white")
                    background.paste(image, mask=image.getchannel("A"))
                    image = background
                else:
                    image = image.convert("RGB")
            output = io.BytesIO()
            image.save(output, format="JPEG", quality=80, optimize=True)
            return output.getvalue()
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError) as error:
        raise InvalidReceiptImageError("Die Datei ist kein lesbares Bild.") from error


class InvalidReceiptImageError(ValueError):
    pass


def _render_pdf_pages(pdf_bytes: bytes, max_pages: int) -> list[bytes]:
    import pymupdf

    try:
        with pymupdf.open(stream=pdf_bytes, filetype="pdf") as document:
            if document.is_encrypted or not document.page_count or document.page_count > max_pages:
                raise InvalidReceiptImageError("Die PDF-Datei ist leer, geschützt oder enthält zu viele Seiten.")
            pages = []
            for page in document:
                bounds = page.rect
                scale = min(1.0, 1600 / bounds.width, 1600 / bounds.height)
                pages.append(page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False).tobytes("jpeg"))
            return pages
    except InvalidReceiptImageError:
        raise
    except Exception as error:
        raise InvalidReceiptImageError("Die PDF-Datei konnte nicht gelesen werden.") from error


def _prepare_images(uploads: Sequence[bytes | tuple[bytes, str]]) -> tuple[bytes, list[bytes]]:
    pages: list[bytes] = []
    try:
        for upload in uploads:
            data, media_type = upload if isinstance(upload, tuple) else (upload, "image/jpeg")
            pages.extend(_render_pdf_pages(data, 10 - len(pages)) if media_type == "application/pdf" else [compress_image(data)])
            if len(pages) > 10:
                raise InvalidReceiptImageError("Ein Beleg darf höchstens 10 Seiten enthalten.")
    except InvalidReceiptImageError:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError) as error:
        raise InvalidReceiptImageError("Mindestens eine Datei ist kein lesbares Bild oder PDF.") from error
    if not pages:
        raise InvalidReceiptImageError("Keine lesbaren Belegseiten gefunden.")
    if len(pages) == 1:
        return pages[0], pages
    images = [Image.open(io.BytesIO(page)).convert("RGB") for page in pages]
    try:
        canvas = Image.new("RGB", (max(image.width for image in images), sum(image.height for image in images)), "white")
        offset = 0
        for image in images:
            canvas.paste(image, ((canvas.width - image.width) // 2, offset))
            offset += image.height
        canvas.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
        output = io.BytesIO()
        canvas.save(output, format="JPEG", quality=80, optimize=True)
        return output.getvalue(), pages
    finally:
        for image in images:
            image.close()


def extract_receipt(image_bytes: bytes | Sequence[bytes | tuple[bytes, str]], settings: Settings) -> tuple[bytes, dict]:
    uploads = [image_bytes] if isinstance(image_bytes, bytes) else image_bytes
    compressed, pages = _prepare_images(uploads)
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY ist auf dem Server nicht konfiguriert.")
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=settings.gemini_api_key)
    prompt = (
        "Lies ausschließlich den Zahlungsempfänger, das aufgedruckte Datum (YYYY-MM-DD oder null), "
        "die Endkosten/Gesamtsumme nach Rabatten, Gutscheinen und Pfand (negative Summe bei Gutschriften) "
        "und eine kurze Beschreibung der Leistung. Keine Artikelzeilen und keine Kategorie ausgeben. "
        "Fehlende oder unlesbare Werte als null, außer Zahlungsempfänger und Leistung."
    )
    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=[prompt, *[types.Part.from_bytes(data=page, mime_type="image/jpeg") for page in pages]],
        config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=ReceiptExtraction),
    )
    parsed = response.parsed
    if isinstance(parsed, ReceiptExtraction):
        result = parsed
    elif parsed is not None:
        result = ReceiptExtraction.model_validate(parsed)
    elif response.text:
        result = ReceiptExtraction.model_validate(json.loads(response.text))
    else:
        raise ValueError("Gemini hat keine auswertbare strukturierte Antwort geliefert.")
    if not math.isfinite(result.total_cost):
        raise ValueError("Gemini hat keinen gültigen Endbetrag geliefert.")
    return compressed, {
        "recipient_raw": result.recipient_raw.strip(),
        "date": result.date.isoformat() if result.date else None,
        "total_cost": round(result.total_cost, 2),
        "suggested_service": result.suggested_service.strip(),
    }


def validate_save_draft(payload: SaveDraft) -> dict:
    cost = float(payload.cost)
    if not math.isfinite(cost):
        raise ValueError("Die Endkosten müssen eine gültige Zahl sein.")
    recipient, service = payload.recipient.strip(), payload.service.strip()
    if not recipient or not service:
        raise ValueError("Zahlungsempfänger und Leistung dürfen nicht leer sein.")
    return {"recipient": recipient, "service": service, "expense_date": payload.date,
            "cost": round(cost, 2), "category_id": payload.category_id}
