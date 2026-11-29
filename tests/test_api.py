from __future__ import annotations

from datetime import date
import sqlite3

from fastapi.testclient import TestClient

from app import main
from app.config import Settings
from app.database import initialize_database, insert_receipt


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
