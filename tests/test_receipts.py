from __future__ import annotations

import io
import sys
import types
from datetime import date

import pytest
import pymupdf
from PIL import Image

from app.config import CATEGORIES
from app.receipts import InvalidReceiptImageError, ReceiptExtraction, _render_pdf_pages, extract_receipt
from app.shops import normalize_shop


def image_bytes() -> bytes:
    output = io.BytesIO()
    Image.new("RGB", (2400, 1200), "white").save(output, format="PNG")
    return output.getvalue()


@pytest.mark.parametrize(
    ("printed_total", "expected_mismatch", "expected_discrepancy"),
    [(1.5, False, 0), (1.6, True, -0.1), (None, True, None)],
)
def test_gemini_extraction_compresses_normalizes_and_flags_totals(
    monkeypatch, settings, printed_total, expected_mismatch, expected_discrepancy
):
    output = ReceiptExtraction(
        shop_raw="REWE Markt GmbH",
        receipt_date=date(2025, 2, 12),
        printed_total=printed_total,
        items=[
            {"item_name": "Milch", "price": 2.0, "category": "Milchprodukte & Eier"},
            {"item_name": "Pfand retour", "price": -0.5, "category": "Pfand & Rabatte"},
        ],
    )
    captured = {}
    types_module = types.ModuleType("google.genai.types")

    class Part:
        @staticmethod
        def from_bytes(data, mime_type):
            captured["image"] = data
            captured["mime_type"] = mime_type
            return ("image", data)

    class GenerateContentConfig:
        def __init__(self, **kwargs):
            captured["config"] = kwargs

    types_module.Part = Part
    types_module.GenerateContentConfig = GenerateContentConfig

    class Models:
        def generate_content(self, **kwargs):
            captured["request"] = kwargs
            return types.SimpleNamespace(parsed=output, text=None)

    class Client:
        def __init__(self, **kwargs):
            assert kwargs == {"api_key": "test-key-never-render"}
            self.models = Models()

    genai_module = types.ModuleType("google.genai")
    genai_module.Client = Client
    genai_module.types = types_module
    google_module = types.ModuleType("google")
    google_module.genai = genai_module
    monkeypatch.setitem(sys.modules, "google", google_module)
    monkeypatch.setitem(sys.modules, "google.genai", genai_module)
    monkeypatch.setitem(sys.modules, "google.genai.types", types_module)

    compressed, draft = extract_receipt(image_bytes(), settings)

    assert compressed.startswith(b"\xff\xd8")
    with Image.open(io.BytesIO(compressed)) as resized:
        assert resized.format == "JPEG"
        assert resized.size == (1600, 800)
    assert captured["mime_type"] == "image/jpeg"
    assert captured["config"]["response_mime_type"] == "application/json"
    assert captured["config"]["response_schema"] is ReceiptExtraction
    assert draft["shop"] == "REWE"
    assert draft["receipt_date"] == "2025-02-12"
    assert draft["calculated_total"] == 1.5
    assert draft["items"][1]["price"] == -0.5
    assert draft["total_mismatch"] is expected_mismatch
    assert draft["discrepancy"] == expected_discrepancy


def test_missing_receipt_date_is_kept_for_user_verification(monkeypatch, settings):
    extraction = ReceiptExtraction(
        shop_raw="Unbekannter Markt",
        receipt_date=None,
        printed_total=3.0,
        items=[{"item_name": "Brot", "price": 3.0, "category": "Backwaren"}],
    )
    fake_google = types.ModuleType("google")
    fake_genai = types.ModuleType("google.genai")
    fake_types = types.ModuleType("google.genai.types")
    fake_genai.Client = lambda **_: types.SimpleNamespace(
        models=types.SimpleNamespace(
            generate_content=lambda **_: types.SimpleNamespace(parsed=extraction, text=None)
        )
    )
    fake_types.Part = types.SimpleNamespace(from_bytes=lambda **kwargs: kwargs)
    fake_types.GenerateContentConfig = lambda **kwargs: kwargs
    fake_genai.types = fake_types
    fake_google.genai = fake_genai
    monkeypatch.setitem(sys.modules, "google", fake_google)
    monkeypatch.setitem(sys.modules, "google.genai", fake_genai)
    monkeypatch.setitem(sys.modules, "google.genai.types", fake_types)

    _, draft = extract_receipt(image_bytes(), settings)

    assert draft["receipt_date"] is None
    assert draft["shop"] == "Unbekannter Markt"
    assert draft["total_mismatch"] is False


def test_multiple_images_are_sent_separately_and_saved_as_a_combined_image(monkeypatch, settings):
    extraction = ReceiptExtraction(
        shop_raw="REWE",
        receipt_date=date(2025, 2, 12),
        printed_total=3.0,
        items=[{"item_name": "Brot", "price": 3.0, "category": "Backwaren"}],
    )
    captured_pages = []
    fake_google = types.ModuleType("google")
    fake_genai = types.ModuleType("google.genai")
    fake_types = types.ModuleType("google.genai.types")
    fake_types.Part = types.SimpleNamespace(
        from_bytes=lambda **kwargs: captured_pages.append(kwargs["data"]) or kwargs
    )
    fake_types.GenerateContentConfig = lambda **kwargs: kwargs
    fake_genai.Client = lambda **_: types.SimpleNamespace(
        models=types.SimpleNamespace(
            generate_content=lambda **_: types.SimpleNamespace(parsed=extraction, text=None)
        )
    )
    fake_genai.types = fake_types
    fake_google.genai = fake_genai
    monkeypatch.setitem(sys.modules, "google", fake_google)
    monkeypatch.setitem(sys.modules, "google.genai", fake_genai)
    monkeypatch.setitem(sys.modules, "google.genai.types", fake_types)

    combined, _ = extract_receipt([image_bytes(), image_bytes()], settings)

    assert len(captured_pages) == 2
    with Image.open(io.BytesIO(combined)) as image:
        assert image.format == "JPEG"
        assert image.size == (1600, 1600)


def test_pdf_pages_are_rendered_and_sent_as_images(monkeypatch, settings):
    extraction = ReceiptExtraction(
        shop_raw="REWE",
        receipt_date=date(2025, 2, 12),
        printed_total=3.0,
        items=[{"item_name": "Brot", "price": 3.0, "category": "Backwaren"}],
    )
    document = pymupdf.open()
    document.new_page().insert_text((72, 72), "REWE Beleg")
    document.new_page().insert_text((72, 72), "Seite zwei")
    pdf_bytes = document.tobytes()
    document.close()
    captured_pages = []
    fake_google = types.ModuleType("google")
    fake_genai = types.ModuleType("google.genai")
    fake_types = types.ModuleType("google.genai.types")
    fake_types.Part = types.SimpleNamespace(
        from_bytes=lambda **kwargs: captured_pages.append(kwargs["data"]) or kwargs
    )
    fake_types.GenerateContentConfig = lambda **kwargs: kwargs
    fake_genai.Client = lambda **_: types.SimpleNamespace(
        models=types.SimpleNamespace(
            generate_content=lambda **_: types.SimpleNamespace(parsed=extraction, text=None)
        )
    )
    fake_genai.types = fake_types
    fake_google.genai = fake_genai
    monkeypatch.setitem(sys.modules, "google", fake_google)
    monkeypatch.setitem(sys.modules, "google.genai", fake_genai)
    monkeypatch.setitem(sys.modules, "google.genai.types", fake_types)

    combined, _ = extract_receipt([(pdf_bytes, "application/pdf")], settings)

    assert len(captured_pages) == 2
    assert all(page.startswith(b"\xff\xd8") for page in captured_pages)
    with Image.open(io.BytesIO(combined)) as preview:
        assert preview.format == "JPEG"
        assert preview.height > preview.width


def test_pdf_page_limit_is_enforced_before_rendering():
    document = pymupdf.open()
    for _ in range(11):
        document.new_page()
    pdf_bytes = document.tobytes()
    document.close()

    with pytest.raises(InvalidReceiptImageError, match="höchstens 10 Seiten"):
        _render_pdf_pages(pdf_bytes, 10)


def test_normalization_aliases_and_fallback():
    assert normalize_shop("ALDI SÜD Filiale 123") == "ALDI"
    assert normalize_shop("Unbekannter Markt", {"unbekannter markt": "Musterladen"}) == "Musterladen"
    assert normalize_shop("REWE", {"rewe": "Musterladen"}) == "Musterladen"
    assert normalize_shop("   ") == "Unbekannt"
    assert CATEGORIES[-1] == "Sonstiges"
