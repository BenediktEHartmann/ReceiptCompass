from __future__ import annotations

import sqlite3
from datetime import date

from fastapi.testclient import TestClient

from app import main
from app.database import initialize_database


def test_legacy_schema_migrates_categories_and_preserves_receipts(tmp_path):
    database = tmp_path / "legacy.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.executescript(
            """
            CREATE TABLE receipts (
                receipt_id INTEGER PRIMARY KEY AUTOINCREMENT,
                shop TEXT NOT NULL,
                receipt_date TEXT NOT NULL,
                total REAL NOT NULL,
                image_file_path TEXT,
                added_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE items (
                item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                receipt_id INTEGER NOT NULL,
                item_name TEXT NOT NULL,
                price REAL NOT NULL,
                category TEXT NOT NULL,
                FOREIGN KEY (receipt_id) REFERENCES receipts(receipt_id) ON DELETE CASCADE
            );
            INSERT INTO receipts (shop, receipt_date, total) VALUES ('REWE', '2025-03-05', 4.5);
            INSERT INTO items (receipt_id, item_name, price, category)
            VALUES (1, 'Brot', 4.5, 'Backwaren');
            """
        )

    initialize_database(database)
    initialize_database(database)

    with sqlite3.connect(database) as connection:
        connection.row_factory = sqlite3.Row
        assert connection.execute("SELECT company FROM receipts").fetchone()["company"] == "REWE"
        item = connection.execute(
            "SELECT category_id, subcategory_id FROM items"
        ).fetchone()
        assert item["category_id"] is not None
        assert item["subcategory_id"] is None
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


def test_category_api_safe_delete_and_receipt_assignment(monkeypatch, settings):
    monkeypatch.setattr(main, "get_settings", lambda: settings)
    main.drafts.clear()

    with TestClient(main.app) as client:
        assert client.get("/api/categories").json() == []
        category = client.post(
            "/api/categories",
            json={"name": "Wohnen", "color": "#3568A8", "monthly_budget": 250},
        )
        assert category.status_code == 200
        category_id = category.json()["category_id"]
        assert client.post(
            f"/api/categories/{category_id}/subcategories", json={"name": "Strom"}
        ).status_code == 404
        receipt = client.post(
            "/api/receipts/manual",
            json={
                "shop": "Stadtwerke",
                "receipt_date": date.today().isoformat(),
                "items": [
                    {
                        "item_name": "Abschlag",
                        "price": 75,
                        "category_id": category_id,
                    }
                ],
            },
        )
        assert receipt.status_code == 200
        receipt_id = receipt.json()["receipt_id"]
        item = client.get(f"/api/receipts/{receipt_id}").json()["items"][0]
        assert item["category_id"] == category_id
        assert "subcategory" not in item
        assert "subcategory_id" not in item

        assert client.delete(f"/api/categories/{category_id}").status_code == 409
        deleted = client.delete(f"/api/categories/{category_id}?uncategorize=true")
        assert deleted.status_code == 200
        item = client.get(f"/api/receipts/{receipt_id}").json()["items"][0]
        assert item["category_id"] is None
        assert "subcategory_id" not in item


def test_analytics_supports_ytd_and_historical_month(monkeypatch, settings):
    monkeypatch.setattr(main, "get_settings", lambda: settings)
    main.drafts.clear()
    year = date.today().year - 1
    with TestClient(main.app) as client:
        category = client.post(
            "/api/categories",
            json={"name": "Alltag", "color": "#176B53", "monthly_budget": 100},
        ).json()
        for receipt_date, amount in (
            (f"{year}-01-03", 12),
            (f"{year}-03-22", 8),
            (f"{year - 1}-03-22", 99),
        ):
            response = client.post(
                "/api/receipts/manual",
                json={
                    "shop": "Gießwein",
                    "receipt_date": receipt_date,
                    "items": [
                        {
                            "item_name": "Einkauf",
                            "price": amount,
                            "category_id": category["category_id"],
                        }
                    ],
                },
            )
            assert response.status_code == 200

        ytd = client.get(f"/api/analytics?period=ytd&year={year}").json()
        assert ytd["grand_total"] == 20
        assert [row["month"] for row in ytd["monthly"]] == [
            f"{year}-{month:02d}" for month in range(1, 13)
        ]
        march = client.get(f"/api/analytics?period=month&year={year}&month=3").json()
        assert march["grand_total"] == 8
        detail = client.get(
            f"/api/categories/{category['category_id']}/analytics?period=month&year={year}&month=3"
        ).json()
        assert detail["total"] == 8
        assert detail["receipts"][0]["items"][0]["item_name"] == "Einkauf"
        assert "subcategories" not in detail


def test_legacy_schema_migrates_categories_and_preserves_receipts(tmp_path):
    database = tmp_path / "legacy.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.executescript("""
            CREATE TABLE categories (category_id INTEGER PRIMARY KEY, name TEXT NOT NULL, color TEXT);
            INSERT INTO categories VALUES (1, 'Haushalt', '#557A95');
            CREATE TABLE receipts (receipt_id INTEGER PRIMARY KEY, shop TEXT, receipt_date TEXT, total REAL,
                                   image_file_path TEXT, added_at TEXT);
            CREATE TABLE items (item_id INTEGER PRIMARY KEY, receipt_id INTEGER, item_name TEXT,
                                price REAL, category TEXT);
            INSERT INTO receipts VALUES (1, 'Stadt Groß-Bieberau', '2025-03-05', 4.5, NULL, '2025-03-05T12:00:00+00:00');
            INSERT INTO items VALUES (1, 1, 'Position', 4.5, 'Haushalt');
            CREATE TABLE subcategories (subcategory_id INTEGER PRIMARY KEY, category_id INTEGER, name TEXT);
            INSERT INTO subcategories VALUES (1, 1, 'Alt');
        """)
    initialize_database(database)
    initialize_database(database)
    with sqlite3.connect(database) as connection:
        connection.row_factory = sqlite3.Row
        expense = connection.execute("SELECT * FROM expenses").fetchone()
        assert expense["recipient"] == "Stadt Groß-Bieberau"
        assert expense["date"] == "2025-03-05" and expense["cost"] == 4.5
        assert connection.execute("SELECT name FROM categories WHERE category_id = ?", (expense["category_id"],)).fetchone()[0] == "Haushalt"
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert not {"receipts", "items", "subcategories"}.intersection(tables)
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


def test_category_api_safe_delete_and_receipt_assignment(monkeypatch, settings):
    monkeypatch.setattr(main, "get_settings", lambda: settings)
    monkeypatch.setattr("app.maintenance.get_settings", lambda: settings)
    with TestClient(main.app) as client:
        category = client.post("/api/categories", json={"name": "Wohnen", "color": "#3568A8", "monthly_budget": 250})
        assert category.status_code == 200
        category_id = category.json()["category_id"]
        assert client.post("/api/categories", json={"name": "Duplikat", "color": "red"}).status_code == 422
        assert client.post("/api/categories", json={"name": "Wohnen", "color": "#3568A8"}).status_code == 409
        assert client.post("/api/categories", json={"name": "Ungültiges Budget", "color": "#3568A8", "monthly_budget": -1}).status_code == 422
        updated = client.put(f"/api/categories/{category_id}", json={"name": "Wohnen", "color": "#AA8844", "monthly_budget": 275})
        assert updated.status_code == 200
        assert updated.json()["color"] == "#AA8844" and updated.json()["monthly_budget"] == 275
        assert client.get("/api/categories").json()[0]["category_id"] == category_id
        expense = client.post("/api/expenses", json={"recipient": "Stadtwerke", "service": "Abschlag",
            "date": date.today().isoformat(), "cost": 75, "category_id": category_id})
        assert expense.status_code == 200
        assert client.delete(f"/api/categories/{category_id}").status_code == 409
        assert client.delete(f"/api/categories/{category_id}?uncategorize=true").status_code == 200
        stored = client.get(f"/api/expenses/{expense.json()['expense_id']}").json()
        assert stored["category_id"] is None
        assert "items" not in stored and "subcategory_id" not in stored


def test_analytics_supports_ytd_and_historical_month(monkeypatch, settings):
    monkeypatch.setattr(main, "get_settings", lambda: settings)
    monkeypatch.setattr("app.maintenance.get_settings", lambda: settings)
    year = date.today().year - 1
    with TestClient(main.app) as client:
        category = client.post("/api/categories", json={"name": "Alltag", "color": "#176B53", "monthly_budget": 100}).json()
        for expense_date, amount in ((f"{year}-01-03", 12), (f"{year}-03-22", 8), (f"{year - 1}-03-22", 99)):
            assert client.post("/api/expenses", json={"recipient": "Gießwein", "service": "Einkauf",
                "date": expense_date, "cost": amount, "category_id": category["category_id"]}).status_code == 200
        ytd = client.get(f"/api/analytics?period=ytd&year={year}").json()
        assert ytd["grand_total"] == 20 and len(ytd["monthly"]) == 12
        march = client.get(f"/api/analytics?period=month&year={year}&month=3").json()
        assert march["grand_total"] == 8
        detail = client.get(f"/api/categories/{category['category_id']}/analytics?period=month&year={year}&month=3").json()
        assert detail["total"] == 8
        assert detail["expenses"][0]["recipient"] == "Gießwein"
        assert detail["breakdowns"]["recipients"][0]["percentage"] == 100