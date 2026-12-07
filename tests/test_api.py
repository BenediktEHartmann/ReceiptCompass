from __future__ import annotations

from datetime import date
import io
import sqlite3
import sys
import types

from fastapi.testclient import TestClient
from PIL import Image

from app import main
from app.config import Settings
from app.database import add_category, initialize_database, insert_expense
from app.receipts import ReceiptExtraction


def configure(monkeypatch, settings):
    monkeypatch.setattr(main, "get_settings", lambda: settings)
    monkeypatch.setattr("app.maintenance.get_settings", lambda: settings)
    main.drafts.clear()


def test_upload_review_confirm_history_and_delete(monkeypatch, settings):
    configure(monkeypatch, settings)
    compressed = b"compressed-jpeg"
    extracted = {
        "shop": "REWE",
        "receipt_date": None,
        "items": [{"item_name": "Pfand", "price": -0.5, "category": "Pfand & Rabatte"}],
        "printed_total": -0.5,
        "calculated_total": -0.5,
        "total_mismatch": False,
        "discrepancy": 0,
    }
    monkeypatch.setattr(main, "extract_receipt", lambda *_: (compressed, extracted))
    with TestClient(main.app) as client:
        response = client.post(
            "/api/drafts",
            files={"file": ("receipt.png", b"image bytes", "image/png")},
        )
        assert response.status_code == 200
        draft = response.json()
        assert draft["receipt_date"] is None
        assert draft["items"][0]["price"] == -0.5
        assert list(settings.receipts_dir.iterdir()) == []

        payload = {
            "shop": "REWE",
            "receipt_date": date.today().isoformat(),
            "items": [{"item_name": "Pfand", "price": -0.5, "category": "Pfand & Rabatte"}],
        }
        saved = client.post(f"/api/drafts/{draft['draft_id']}/confirm", json=payload)
        assert saved.status_code == 200
        receipt_id = saved.json()["receipt_id"]
        rows = client.get("/api/receipts").json()
        assert rows[0]["total"] == -0.5
        assert rows[0]["image_available"] is True
        assert "image_file_path" not in rows[0]
        detail = client.get(f"/api/receipts/{receipt_id}").json()
        assert detail["image_available"] is True
        assert "image_file_path" not in detail
        image_response = client.get(f"/api/receipts/{receipt_id}/image")
        assert image_response.content == compressed
        assert client.get("/api/analytics?months=12").json()["grand_total"] == -0.5
        assert client.delete(f"/api/receipts/{receipt_id}").status_code == 200
        assert client.get("/api/receipts").json() == []
        assert list(settings.receipts_dir.iterdir()) == []


def test_invalid_upload_analytics_range_and_api_key_not_leaked(monkeypatch, settings):
    configure(monkeypatch, settings)
    with TestClient(main.app) as client:
        response = client.post(
            "/api/drafts",
            files={"file": ("receipt.txt", b"not an image", "text/plain")},
        )
        assert response.status_code == 415
        assert client.get("/api/analytics?months=13").status_code == 422
        page = client.get("/")
        assert page.status_code == 200
        assert 'data-language="de"' in page.text
        assert 'data-language="en"' in page.text
        assert page.text.count('class="language-flag flag-') == 2
        assert 'id="language-select"' not in page.text
        assert "/static/app.js?v=20261129-data1" in page.text
        assert "/static/style.css?v=20261129-data1" in page.text
        assert "/static/data-tools.css?v=20261129-data1" in page.text
        assert 'id="drop-zone"' in page.text
        assert settings.gemini_api_key not in page.text
        script = client.get("/static/app.js?v=20261129-data1")
        stylesheet = client.get("/static/style.css?v=20261129-data1")
        assert script.status_code == 200
        assert 'querySelectorAll(".language-button")' in script.text
        assert stylesheet.status_code == 200
        assert ".flag-de" in stylesheet.text
        assert ".flag-uk" in stylesheet.text
        assert settings.gemini_api_key not in response.text


def test_multiple_images_are_uploaded_as_one_draft(monkeypatch, settings):
    configure(monkeypatch, settings)
    extracted = {
        "shop": "REWE",
        "receipt_date": date.today().isoformat(),
        "items": [{"item_name": "Milch", "price": 1.5, "category": "Milchprodukte & Eier"}],
        "printed_total": 1.5,
        "calculated_total": 1.5,
        "total_mismatch": False,
        "discrepancy": 0,
    }
    uploaded_pages = []

    def fake_extract(images, _settings):
        uploaded_pages.extend(images)
        return b"combined-jpeg", extracted

    monkeypatch.setattr(main, "extract_receipt", fake_extract)
    with TestClient(main.app) as client:
        response = client.post(
            "/api/drafts",
            files=[
                ("files", ("receipt-1.jpg", b"first page", "image/jpeg")),
                ("files", ("receipt-2.jpg", b"second page", "image/jpeg")),
            ],
        )
        assert response.status_code == 200
        assert uploaded_pages == [
            (b"first page", "image/jpeg"),
            (b"second page", "image/jpeg"),
        ]
        draft = response.json()
        assert draft["shop"] == "REWE"
        saved = client.post(
            f"/api/drafts/{draft['draft_id']}/confirm",
            json={
                "shop": "REWE",
                "receipt_date": date.today().isoformat(),
                "items": [{"item_name": "Milch", "price": 1.5, "category": "Milchprodukte & Eier"}],
            },
        )
        assert saved.status_code == 200
        saved_images = list(settings.receipts_dir.iterdir())
        assert len(saved_images) == 1
        assert saved_images[0].read_bytes() == b"combined-jpeg"


def test_corrected_shop_is_learned_for_future_receipts(monkeypatch, settings):
    configure(monkeypatch, settings)
    extracted = {
        "shop": "Unbekannter Markt",
        "shop_raw": "Unbekannter Markt",
        "receipt_date": date.today().isoformat(),
        "items": [{"item_name": "Brot", "price": 2, "category": "Backwaren"}],
        "printed_total": 2,
        "calculated_total": 2,
        "total_mismatch": False,
        "discrepancy": 0,
    }
    monkeypatch.setattr(main, "extract_receipt", lambda *_: (b"jpeg", extracted.copy()))
    with TestClient(main.app) as client:
        upload = {"file": ("receipt.jpg", b"image", "image/jpeg")}
        first = client.post("/api/drafts", files=upload).json()
        assert first["shop"] == "Unbekannter Markt"
        saved = client.post(
            f"/api/drafts/{first['draft_id']}/confirm",
            json={
                "shop": "Musterladen",
                "receipt_date": date.today().isoformat(),
                "items": [{"item_name": "Brot", "price": 2, "category": "Backwaren"}],
            },
        )
        assert saved.status_code == 200
        assert client.get("/api/shops").json() == ["Musterladen"]

        subsequent = client.post("/api/drafts", files=upload)
        assert subsequent.status_code == 200
        assert subsequent.json()["shop"] == "Musterladen"


def test_pdf_upload_is_accepted_as_one_receipt(monkeypatch, settings):
    configure(monkeypatch, settings)
    received = []
    monkeypatch.setattr(
        main,
        "extract_receipt",
        lambda uploads, _settings: received.extend(uploads)
        or (
            b"pdf-preview-jpeg",
            {
                "shop": "REWE",
                "receipt_date": date.today().isoformat(),
                "items": [],
                "printed_total": 0,
                "calculated_total": 0,
                "total_mismatch": False,
                "discrepancy": 0,
            },
        ),
    )
    with TestClient(main.app) as client:
        response = client.post(
            "/api/drafts",
            files={"files": ("receipt.pdf", b"%PDF-1.7 placeholder", "application/pdf")},
        )
        assert response.status_code == 200
        assert received == [(b"%PDF-1.7 placeholder", "application/pdf")]


def test_unreadable_image_returns_clear_client_error(monkeypatch, settings):
    configure(monkeypatch, settings)
    with TestClient(main.app) as client:
        response = client.post(
            "/api/drafts",
            files={"file": ("receipt.jpg", b"not an image", "image/jpeg")},
        )
        assert response.status_code == 400
        assert response.json()["detail"] == "Mindestens eine Datei ist kein lesbares Bild oder PDF."


def test_cancelled_and_expired_drafts_do_not_save(monkeypatch, settings):
    configure(monkeypatch, settings)
    monkeypatch.setattr(
        main, "extract_receipt",
        lambda *_: (b"jpeg", {"shop": "LIDL", "receipt_date": date.today().isoformat(), "items": []}),
    )
    with TestClient(main.app) as client:
        draft = client.post(
            "/api/drafts",
            files={"file": ("receipt.jpg", b"data", "image/jpeg")},
        ).json()
        assert client.delete(f"/api/drafts/{draft['draft_id']}").json()["cancelled"]
        assert client.post(
            f"/api/drafts/{draft['draft_id']}/confirm",
            json={"shop": "LIDL", "receipt_date": "2025-01-01", "items": [
                {"item_name": "Item", "price": 1, "category": "Sonstiges"}
            ]},
        ).status_code == 404
        assert client.get("/api/receipts").json() == []
        assert list(settings.receipts_dir.iterdir()) == []


def test_pin_authentication(monkeypatch, settings):
    from dataclasses import replace

    configure(monkeypatch, replace(settings, app_pin="1234"))
    with TestClient(main.app) as client:
        assert client.get("/").status_code == 401
        assert client.get("/", auth=("receipt", "1234")).status_code == 200


def test_manual_receipt_is_saved_without_an_image(monkeypatch, settings):
    configure(monkeypatch, settings)
    with TestClient(main.app) as client:
        response = client.post(
            "/api/receipts/manual",
            json={
                "shop": "Local Shop",
                "receipt_date": date.today().isoformat(),
                "items": [
                    {"item_name": "Apples", "price": 2.45, "category": "Obst & Gemüse"}
                ],
            },
        )

        assert response.status_code == 200
        receipt_id = response.json()["receipt_id"]
        receipt = client.get(f"/api/receipts/{receipt_id}").json()
        assert receipt["shop"] == "Local Shop"
        assert receipt["total"] == 2.45
        assert receipt["image_available"] is False
        assert receipt["items"][0]["category"] == "Obst & Gemüse"
        assert list(settings.receipts_dir.iterdir()) == []


def test_database_export_and_import_api(monkeypatch, settings, tmp_path):
    configure(monkeypatch, settings)
    insert_receipt(
        "Current database",
        date.today(),
        [{"item_name": "Current", "price": 1, "category": "Sonstiges"}],
        None,
        settings.database_path,
    )
    imported_path = tmp_path / "import.sqlite3"
    initialize_database(imported_path)
    insert_receipt(
        "Imported database",
        date.today(),
        [{"item_name": "Imported", "price": 3, "category": "Backwaren"}],
        None,
        imported_path,
    )

    with TestClient(main.app) as client:
        exported = client.get("/api/database/export")
        assert exported.status_code == 200
        assert exported.headers["content-disposition"].endswith(
            f'filename="receipt-kompass-{date.today().isoformat()}.sqlite3"'
        )
        with sqlite3.connect(":memory:") as exported_db:
            exported_db.deserialize(exported.content)
            assert exported_db.execute("SELECT COUNT(*) FROM receipts").fetchone()[0] == 1

        imported = client.post(
            "/api/database/import",
            files={"file": ("backup.sqlite3", imported_path.read_bytes(), "application/octet-stream")},
        )
        assert imported.status_code == 200
        receipts = client.get("/api/receipts").json()
        assert [receipt["shop"] for receipt in receipts] == ["Imported database"]
        backups = list(settings.backups_dir.glob("receipts-before-import-*.sqlite3"))
        assert len(backups) == 1
        with sqlite3.connect(backups[0]) as backup_db:
            assert backup_db.execute("SELECT shop FROM receipts").fetchone()[0] == "Current database"


def test_invalid_database_import_does_not_replace_database(monkeypatch, settings):
    configure(monkeypatch, settings)
    insert_receipt(
        "Keep this",
        date.today(),
        [{"item_name": "Item", "price": 1, "category": "Sonstiges"}],
        None,
        settings.database_path,
    )
    with TestClient(main.app) as client:
        response = client.post(
            "/api/database/import",
            files={"file": ("invalid.sqlite3", b"not a database", "application/octet-stream")},
        )
        assert response.status_code == 400
        assert [receipt["shop"] for receipt in client.get("/api/receipts").json()] == ["Keep this"]
        assert not settings.backups_dir.exists()


def test_upload_review_confirm_history_and_delete(monkeypatch, settings):
    configure(monkeypatch, settings)
    category_id = add_category("Erstattungen", "#2366A8", 50, settings.database_path)["category_id"]
    monkeypatch.setattr(main, "extract_receipt", lambda *_: (
        b"compressed-jpeg", {"recipient_raw": "REWE Markt GmbH", "date": None,
                              "total_cost": -0.5, "suggested_service": "Einkauf"}
    ))
    with TestClient(main.app) as client:
        response = client.post("/api/drafts", files={"file": ("receipt.jpg", b"image", "image/jpeg")})
        assert response.status_code == 200
        draft = response.json()
        assert draft["recipient"] == "REWE"
        assert draft["service"] == "Lebensmitteleinkauf"
        assert draft["date"] is None
        assert draft["cost"] == -0.5
        assert client.get("/api/expenses").json() == []
        assert list(settings.receipts_dir.iterdir()) == []

        saved = client.post(f"/api/drafts/{draft['draft_id']}/confirm", json={
            "recipient": draft["recipient"], "service": draft["service"],
            "date": date.today().isoformat(), "cost": -0.5, "category_id": category_id,
        })
        assert saved.status_code == 200
        expense_id = saved.json()["expense_id"]
        row = client.get("/api/expenses").json()[0]
        assert row["cost"] == -0.5 and row["image_available"]
        assert "image_file_path" not in row
        assert client.get(f"/api/expenses/{expense_id}/image").content == b"compressed-jpeg"
        assert client.get("/api/analytics?period=months&months=12").json()["grand_total"] == -0.5
        assert client.delete(f"/api/expenses/{expense_id}").status_code == 200
        assert client.get("/api/expenses").json() == []
        assert list(settings.receipts_dir.iterdir()) == []


def test_invalid_upload_analytics_range_and_api_key_not_leaked(monkeypatch, settings):
    configure(monkeypatch, settings)
    with TestClient(main.app) as client:
        assert client.post("/api/drafts", files={"file": ("receipt.txt", b"no", "text/plain")}).status_code == 415
        assert client.get("/api/analytics?months=13").status_code == 422
        assert client.get("/api/analytics?period=invalid").status_code == 422
        page = client.get("/")
        assert page.status_code == 200
        assert 'accept="image/jpeg,image/png,image/webp,application/pdf,.jpg,.jpeg,.png,.webp,.pdf"' in page.text
        assert 'capture="environment" multiple' in page.text
        assert "Zahlungsempfänger" in page.text and "GEMINI_API_KEY" not in page.text
        assert settings.gemini_api_key not in page.text
        assert client.get("/static/tracker.js").status_code == 200
        assert settings.gemini_api_key not in client.get("/api/health").text


def test_multiple_images_are_uploaded_as_one_draft(monkeypatch, settings):
    configure(monkeypatch, settings)
    captured = []
    monkeypatch.setattr(main, "extract_receipt", lambda files, _settings: captured.extend(files) or (
        b"jpeg", {"recipient_raw": "REWE", "date": date.today().isoformat(),
                  "total_cost": 12, "suggested_service": "Einkauf"}
    ))
    with TestClient(main.app) as client:
        response = client.post("/api/drafts", files=[
            ("files", ("one.jpg", b"one", "image/jpeg")), ("files", ("two.png", b"two", "image/png")),
        ])
        assert response.status_code == 200
        assert captured == [(b"one", "image/jpeg"), (b"two", "image/png")]
        assert response.json()["recipient"] == "REWE"


def test_corrected_shop_is_learned_for_future_receipts(monkeypatch, settings):
    configure(monkeypatch, settings)
    with TestClient(main.app) as client:
        assert client.get("/api/service-suggestion?recipient=REWE%20Markt%20GmbH").json() == {
            "recipient": "REWE", "service": "Lebensmitteleinkauf"
        }
        assert client.get("/api/service-suggestion?recipient=ENTEGA%20Energie%20GmbH").json() == {
            "recipient": "Entega", "service": "Energie & Internet"
        }


def test_pdf_upload_is_accepted_as_one_receipt(monkeypatch, settings):
    configure(monkeypatch, settings)
    captured = []
    monkeypatch.setattr(main, "extract_receipt", lambda uploads, _settings: captured.extend(uploads) or (
        b"pdf-preview", {"recipient_raw": "Stadt Groß-Bieberau", "date": None,
                         "total_cost": 3, "suggested_service": "Gebühren"}
    ))
    with TestClient(main.app) as client:
        response = client.post("/api/drafts", files={"file": ("bill.pdf", b"pdf", "application/pdf")})
        assert response.status_code == 200
        assert captured == [(b"pdf", "application/pdf")]


def test_unreadable_image_returns_clear_client_error(monkeypatch, settings):
    configure(monkeypatch, settings)
    with TestClient(main.app) as client:
        response = client.post("/api/drafts", files={"file": ("receipt.jpg", b"not an image", "image/jpeg")})
        assert response.status_code == 400
        assert "lesbares Bild" in response.json()["detail"]


def test_cancelled_and_expired_drafts_do_not_save(monkeypatch, settings):
    configure(monkeypatch, settings)
    monkeypatch.setattr(main, "extract_receipt", lambda *_: (
        b"jpeg", {"recipient_raw": "LIDL", "date": None, "total_cost": 2, "suggested_service": "Einkauf"}
    ))
    with TestClient(main.app) as client:
        draft = client.post("/api/drafts", files={"file": ("receipt.jpg", b"image", "image/jpeg")}).json()
        assert client.delete(f"/api/drafts/{draft['draft_id']}").json()["cancelled"]
        payload = {"recipient": "LIDL", "service": "Einkauf", "date": "2025-01-01", "cost": 2}
        assert client.post(f"/api/drafts/{draft['draft_id']}/confirm", json=payload).status_code == 404
        assert client.get("/api/expenses").json() == []
        assert list(settings.receipts_dir.iterdir()) == []


def test_pin_authentication(monkeypatch, settings):
    from dataclasses import replace
    configure(monkeypatch, replace(settings, app_pin="1234"))
    with TestClient(main.app) as client:
        assert client.get("/").status_code == 401
        assert client.get("/", auth=("receipt", "1234")).status_code == 200


def test_manual_receipt_is_saved_without_an_image(monkeypatch, settings):
    configure(monkeypatch, settings)
    category = add_category("Haushalt", "#176B53", None, settings.database_path)
    with TestClient(main.app) as client:
        response = client.post("/api/expenses", json={
            "recipient": "Local Shop", "service": "Einkauf", "date": date.today().isoformat(),
            "cost": 2.45, "category_id": category["category_id"],
        })
        assert response.status_code == 200
        row = client.get(f"/api/expenses/{response.json()['expense_id']}").json()
        assert row["recipient"] == "Local Shop" and row["cost"] == 2.45
        assert row["image_available"] is False
        assert list(settings.receipts_dir.iterdir()) == []


def test_database_export_and_import_api(monkeypatch, settings, tmp_path):
    configure(monkeypatch, settings)
    category = add_category("Alt", "#176B53", None, settings.database_path)
    insert_expense("Current", "Service", date.today(), 1, category["category_id"], database_path=settings.database_path)
    imported_path = tmp_path / "import.sqlite3"
    initialize_database(imported_path)
    imported_category = add_category("Neu", "#357A5B", None, imported_path)
    insert_expense("Imported", "Service", date.today(), 3, imported_category["category_id"], database_path=imported_path)
    with TestClient(main.app) as client:
        exported = client.get("/api/database/export")
        with sqlite3.connect(":memory:") as database:
            database.deserialize(exported.content)
            assert database.execute("SELECT COUNT(*) FROM expenses").fetchone()[0] == 1
        response = client.post("/api/database/import", files={"file": ("backup.sqlite3", imported_path.read_bytes(), "application/octet-stream")})
        assert response.status_code == 200
        assert [row["recipient"] for row in client.get("/api/expenses").json()] == ["Imported"]
        assert len(list(settings.backups_dir.glob("expenses-before-import-*.sqlite3"))) == 1


def test_invalid_database_import_does_not_replace_database(monkeypatch, settings):
    configure(monkeypatch, settings)
    with TestClient(main.app) as client:
        client.post("/api/expenses", json={"recipient": "Keep", "service": "Test", "date": date.today().isoformat(), "cost": 1})
        response = client.post("/api/database/import", files={"file": ("invalid.sqlite3", b"not a database", "application/octet-stream")})
        assert response.status_code == 400
        assert [row["recipient"] for row in client.get("/api/expenses").json()] == ["Keep"]
        assert not settings.backups_dir.exists()


def test_mocked_gemini_upload_to_confirmed_expense(monkeypatch, settings):
    configure(monkeypatch, settings)
    category_id = add_category("Gutschriften", "#B56576", None, settings.database_path)["category_id"]
    captured = {}
    extraction = ReceiptExtraction(recipient_raw="REWE Markt GmbH", date=None, total_cost=-2.5,
                                   suggested_service="Unpassender Vorschlag")
    types_module = types.ModuleType("google.genai.types")
    class Part:
        @staticmethod
        def from_bytes(data, mime_type):
            captured["image"] = data
            captured["mime_type"] = mime_type
            return data
    class GenerateContentConfig:
        def __init__(self, **kwargs): captured["config"] = kwargs
    types_module.Part = Part
    types_module.GenerateContentConfig = GenerateContentConfig
    class Models:
        def generate_content(self, **kwargs):
            captured["request"] = kwargs
            return types.SimpleNamespace(parsed=extraction, text=None)
    class Client:
        def __init__(self, **kwargs):
            assert kwargs == {"api_key": settings.gemini_api_key}
            self.models = Models()
    genai = types.ModuleType("google.genai")
    genai.Client = Client
    genai.types = types_module
    google = types.ModuleType("google")
    google.genai = genai
    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.genai", genai)
    monkeypatch.setitem(sys.modules, "google.genai.types", types_module)
    image = io.BytesIO()
    Image.new("RGB", (2400, 1200), "white").save(image, format="PNG")
    with TestClient(main.app) as client:
        uploaded = client.post("/api/drafts", files={"file": ("receipt.png", image.getvalue(), "image/png")})
        assert uploaded.status_code == 200
        draft = uploaded.json()
        assert {key: value for key, value in draft.items() if key != "draft_id"} == {
            "recipient": "REWE", "date": None, "cost": -2.5, "service": "Lebensmitteleinkauf",
        }
        assert captured["mime_type"] == "image/jpeg"
        with Image.open(io.BytesIO(captured["image"])) as resized:
            assert resized.size == (1600, 800)
        assert captured["config"]["response_mime_type"] == "application/json"
        assert "recipient_raw" in captured["config"]["response_schema"].model_fields
        assert "category" not in captured["config"]["response_schema"].model_fields
        assert client.get("/api/expenses").json() == []
        saved = client.post(f"/api/drafts/{draft['draft_id']}/confirm", json={
            "recipient": draft["recipient"], "service": draft["service"], "date": "2025-02-01",
            "cost": draft["cost"], "category_id": category_id,
        })
        assert saved.status_code == 200
        expense = client.get(f"/api/expenses/{saved.json()['expense_id']}").json()
        assert (expense["recipient"], expense["service"], expense["cost"], expense["category_id"]) == (
            "REWE", "Lebensmitteleinkauf", -2.5, category_id,
        )


def test_capture_upload_supports_pdf_multiple_files_and_drag_drop(monkeypatch, settings):
    configure(monkeypatch, settings)
    with TestClient(main.app) as client:
        page = client.get("/").text
        script = client.get("/static/tracker.js").text
        assert 'id="drop-zone"' in page
        assert 'multiple' in page
        assert '.pdf' in page
        assert 'id="selected-files-list"' in page
        assert 'addEventListener("drop"' in script
        assert 'form.append("files", file)' in script


def test_multiple_image_and_pdf_uploads_reach_receipt_analyzer(monkeypatch, settings):
    configure(monkeypatch, settings)
    captured = []

    def fake_extract(uploads, _settings):
        captured.extend(uploads)
        return b"preview-jpeg", {
            "recipient_raw": "REWE", "date": date.today().isoformat(),
            "total_cost": 3.5, "suggested_service": "Einkauf",
        }

    monkeypatch.setattr(main, "extract_receipt", fake_extract)
    with TestClient(main.app) as client:
        response = client.post("/api/drafts", files=[
            ("files", ("receipt.jpg", b"image-data", "image/jpeg")),
            ("files", ("receipt.pdf", b"pdf-data", "application/pdf")),
        ])
    assert response.status_code == 200
    assert captured == [(b"image-data", "image/jpeg"), (b"pdf-data", "application/pdf")]


def test_language_switcher_is_visible_accessible_and_persistent(monkeypatch, settings):
    configure(monkeypatch, settings)
    with TestClient(main.app) as client:
        page = client.get("/").text
        script = client.get("/static/tracker.js?v=3").text
        stylesheet = client.get("/static/language.css?v=1").text

    assert page.index('class="brand-mark"') < page.index('class="language-picker"')
    assert 'data-language="de"' in page and 'data-language="en"' in page
    assert 'class="language-flag flag-de"' in page and 'class="language-flag flag-uk"' in page
    assert 'aria-pressed="true"' in page and 'aria-pressed="false"' in page
    assert "Expense Compass" in script and "Payment recipient" in script
    assert 'localStorage.setItem("receipt-language", language)' in script
    assert "document.documentElement.lang = language" in script
    assert ".language-button[aria-pressed=\"true\"]" in stylesheet
    assert ".flag-de" in stylesheet and ".flag-uk" in stylesheet
