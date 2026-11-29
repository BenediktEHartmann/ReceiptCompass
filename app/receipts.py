from __future__ import annotations

import io
import json
import math
from datetime import date
from typing import Literal, Sequence

from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel, ConfigDict, Field

from app.config import CATEGORIES, Settings
from app.shops import normalize_shop

Category = Literal.__getitem__(CATEGORIES)


class ExtractedItem(BaseModel):
    item_name: str
    price: float
    category: Category


class ReceiptExtraction(BaseModel):
    shop_raw: str
    receipt_date: date | None
    printed_total: float | None
    items: list[ExtractedItem]


class DraftItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_name: str = Field(min_length=1, max_length=200)
    price: float
    category: str


class SaveDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")
    shop: str = Field(min_length=1, max_length=120)
    receipt_date: date
    items: list[DraftItem] = Field(min_length=1, max_length=300)


def compress_image(image_bytes: bytes) -> bytes:
    with Image.open(io.BytesIO(image_bytes)) as source:
        image = ImageOps.exif_transpose(source)
        image.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
        if image.mode not in ("RGB", "L"):
            background = Image.new("RGB", image.size, "white")
            if "A" in image.getbands():
                background.paste(image, mask=image.getchannel("A"))
            else:
                background.paste(image.convert("RGB"))
            image = background
        elif image.mode == "L":
            image = image.convert("RGB")
        output = io.BytesIO()
        image.save(output, format="JPEG", quality=80, optimize=True)
    return output.getvalue()


class InvalidReceiptImageError(ValueError):
    pass


def _render_pdf_pages(pdf_bytes: bytes, max_pages: int) -> list[bytes]:
    import pymupdf

    try:
        with pymupdf.open(stream=pdf_bytes, filetype="pdf") as document:
            if document.is_encrypted or not document.page_count:
                raise InvalidReceiptImageError("Die PDF-Datei ist leer oder passwortgeschützt.")
            if document.page_count > max_pages:
                raise InvalidReceiptImageError("Ein Beleg darf höchstens 10 Seiten enthalten.")
            pages = []
            for page in document:
                bounds = page.rect
                if bounds.width <= 0 or bounds.height <= 0:
                    raise InvalidReceiptImageError("Die PDF-Datei enthält eine ungültige Seite.")
                scale = min(1.0, 1600 / bounds.width, 1600 / bounds.height)
                pixmap = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
                pages.append(pixmap.tobytes("jpeg"))
            return pages
    except InvalidReceiptImageError:
        raise
    except Exception as error:
        raise InvalidReceiptImageError("Die PDF-Datei konnte nicht gelesen werden.") from error


def _prepare_images(
    uploads: Sequence[bytes | tuple[bytes, str]],
) -> tuple[bytes, list[bytes]]:
    pages = []
    try:
        for upload in uploads:
            data, media_type = upload if isinstance(upload, tuple) else (upload, "image/jpeg")
            if media_type == "application/pdf":
                pages.extend(_render_pdf_pages(data, 10 - len(pages)))
            else:
                pages.append(compress_image(data))
            if len(pages) > 10:
                raise InvalidReceiptImageError("Ein Beleg darf höchstens 10 Bildseiten enthalten.")
    except InvalidReceiptImageError:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError) as error:
        raise InvalidReceiptImageError("Mindestens eine Datei ist kein lesbares Bild oder PDF.") from error
    if not pages:
        raise InvalidReceiptImageError("Keine lesbaren Belegseiten gefunden.")

    if len(pages) == 1:
        return pages[0], pages

    images = [Image.open(io.BytesIO(page)) for page in pages]
    try:
        width = max(image.width for image in images)
        height = sum(image.height for image in images)
        combined = Image.new("RGB", (width, height), "white")
        offset = 0
        for image in images:
            combined.paste(image, ((width - image.width) // 2, offset))
            offset += image.height
        output = io.BytesIO()
        combined.save(output, format="JPEG", quality=80, optimize=True)
        return output.getvalue(), pages
    finally:
        for image in images:
            image.close()


def extract_receipt(
    image_bytes: bytes | Sequence[bytes | tuple[bytes, str]], settings: Settings
) -> tuple[bytes, dict]:
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY ist auf dem Server nicht konfiguriert.")

    from google import genai
    from google.genai import types

    if isinstance(image_bytes, bytes):
        image_bytes = [image_bytes]
    compressed, pages = _prepare_images(image_bytes)
    client = genai.Client(api_key=settings.gemini_api_key)
    prompt = (
        "Die folgenden Bilder zeigen Seiten oder Ausschnitte desselben Einkaufsbelegs. "
        "Fasse sie als einen Beleg zusammen und zähle keine Position doppelt. "
        "Lies diesen Einkaufsbeleg sorgfältig. Antworte ausschließlich gemäß dem "
        "bereitgestellten JSON-Schema. Preise sind Beträge in der Belegwährung; "
        "Rabatte, Coupons und Pfand-Rückgaben müssen negative Preise sein. "
        "printed_total ist der Endbetrag nach allen Rabatten. Verwende nur die "
        "vorgegebenen Kategorien. Unlesbare oder fehlende Daten als null."
    )
    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=[
            prompt,
            *[types.Part.from_bytes(data=page, mime_type="image/jpeg") for page in pages],
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ReceiptExtraction,
        ),
    )
    parsed = response.parsed
    if isinstance(parsed, ReceiptExtraction):
        extraction = parsed
    elif parsed is not None:
        extraction = ReceiptExtraction.model_validate(parsed)
    elif response.text:
        extraction = ReceiptExtraction.model_validate(json.loads(response.text))
    else:
        raise ValueError("Gemini hat keine auswertbare strukturierte Antwort geliefert.")

    items = [
        {"item_name": item.item_name.strip(), "price": item.price, "category": item.category}
        for item in extraction.items
    ]
    calculated_total = round(sum(item["price"] for item in items), 2)
    printed_total = extraction.printed_total
    discrepancy = round(calculated_total - printed_total, 2) if printed_total is not None else None
    mismatch = printed_total is None or abs(discrepancy or 0) > 0.01
    return compressed, {
        "shop": normalize_shop(extraction.shop_raw),
        "shop_raw": extraction.shop_raw,
        "receipt_date": extraction.receipt_date.isoformat() if extraction.receipt_date else None,
        "items": items,
        "printed_total": printed_total,
        "calculated_total": calculated_total,
        "total_mismatch": mismatch,
        "discrepancy": discrepancy,
    }


def validate_save_draft(payload: SaveDraft) -> dict:
    items: list[dict] = []
    for item in payload.items:
        price = float(item.price)
        if not math.isfinite(price):
            raise ValueError("Jeder Artikelpreis muss eine endliche Zahl sein.")
        if item.category not in CATEGORIES:
            raise ValueError(f"Unbekannte Kategorie: {item.category}")
        name = item.item_name.strip()
        if not name:
            raise ValueError("Der Artikelname darf nicht leer sein.")
        items.append({"item_name": name, "price": round(price, 2), "category": item.category})
    shop = payload.shop.strip()
    if not shop:
        raise ValueError("Der Ladenname darf nicht leer sein.")
    return {"shop": shop, "receipt_date": payload.receipt_date, "items": items}
