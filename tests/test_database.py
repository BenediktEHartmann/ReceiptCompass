from __future__ import annotations

from datetime import date

import pytest

from app.database import (
    analytics,
    connect,
    delete_receipt,
    export_database,
    get_receipt,
    get_shop_aliases,
    import_database,
    initialize_database,
    insert_receipt,
    list_shops,
)


def insert_sample(database, shop="REWE", receipt_date=date(2025, 4, 18), price=4.25):
    return insert_receipt(
        shop,
        receipt_date,
        [
            {"item_name": "Einkauf", "price": price, "category": "Vorratsschrank"},
            {"item_name": "Pfand", "price": -0.25, "category": "Pfand & Rabatte"},
        ],
        None,
        database,
    )


@pytest.mark.parametrize("months", range(1, 13))
def test_analytics_accepts_every_month_window(paths, months):
    insert_sample(paths["database"], receipt_date=date(2025, 4, 18))
    data = analytics(months, paths["database"], today=date(2025, 4, 30))
    assert data["months"] == months
    assert len(data["monthly"]) == months
    assert data["grand_total"] == 4.0
    assert data["shops"] == [{"name": "REWE", "total": 4.0}]
    assert {row["name"] for row in data["categories"]} == {"Vorratsschrank", "Pfand & Rabatte"}


def test_receipt_items_use_foreign_key_cascade(paths):
    receipt_id = insert_sample(paths["database"])
    assert len(get_receipt(receipt_id, paths["database"])["items"]) == 2
    image_path = delete_receipt(receipt_id, paths["database"])
    assert image_path is None
    assert get_receipt(receipt_id, paths["database"]) is None
    with connect(paths["database"]) as connection:
        assert connection.execute("SELECT COUNT(*) FROM items").fetchone()[0] == 0
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_analytics_fills_missing_months_with_zero(paths):
    insert_sample(paths["database"], receipt_date=date(2025, 1, 1))
    result = analytics(3, paths["database"], today=date(2025, 3, 10))
    assert result["monthly"] == [
        {"month": "2025-01", "total": 4.0},
        {"month": "2025-02", "total": 0.0},
        {"month": "2025-03", "total": 0.0},
    ]


def test_corrected_shop_alias_is_persisted(paths):
    insert_receipt(
        "Musterladen",
        date(2025, 4, 18),
        [{"item_name": "Einkauf", "price": 4, "category": "Vorratsschrank"}],
        None,
        paths["database"],
        shop_alias="Unbekannter Markt",
    )
    assert get_shop_aliases(paths["database"]) == {
        "unbekannter markt": "Musterladen"
    }
    assert list_shops(paths["database"]) == ["Musterladen"]


def test_initialize_migrates_existing_english_categories(paths):
    with connect(paths["database"]) as connection:
        connection.execute(
            """INSERT INTO receipts (shop, receipt_date, total)
               VALUES ('REWE', '2025-04-18', 2)"""
        )
        receipt_id = connection.execute("SELECT last_insert_rowid()").fetchone()[0]
        connection.execute(
            """INSERT INTO items (receipt_id, item_name, price, category)
               VALUES (?, 'Brot', 2, 'Bakery')""",
            (receipt_id,),
        )

    initialize_database(paths["database"])

    assert get_receipt(receipt_id, paths["database"])["items"][0]["category"] == "Backwaren"


def test_database_export_and_import_create_pre_import_backup(paths, tmp_path):
    original_id = insert_sample(paths["database"], shop="Original")
    export_path = export_database(tmp_path / "export.sqlite3", paths["database"])
    exported_id = insert_sample(paths["database"], shop="Replacement")
    exported_bytes = export_path.read_bytes()

    backup_path = import_database(
        exported_bytes,
        paths["database"],
        paths["backups"],
    )

    assert get_receipt(original_id, paths["database"])["shop"] == "Original"
    assert get_receipt(exported_id, paths["database"]) is None
    assert backup_path.is_file()
    with connect(backup_path) as connection:
        assert connection.execute("SELECT COUNT(*) FROM receipts").fetchone()[0] == 2
