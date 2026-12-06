from __future__ import annotations

from datetime import date

import pytest

from app.database import (
    add_category, analytics, category_analytics, connect, delete_expense,
    export_database, get_expense, import_database, initialize_database, insert_expense,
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


def insert_sample(database, shop="REWE", receipt_date=date(2025, 4, 18), price=4.25, category_id=None):
    if category_id is None:
        category_id = add_category("Alltag", "#557A95", 100, database)["category_id"]
    return insert_expense(shop, "Einkauf", receipt_date, price, category_id, database_path=database)


@pytest.mark.parametrize("months", range(1, 13))
def test_analytics_accepts_every_month_window(paths, months):
    category_id = add_category("Alltag", "#557A95", 100, paths["database"])["category_id"]
    insert_sample(paths["database"], receipt_date=date(2025, 4, 18), category_id=category_id)
    result = analytics("months", months, database_path=paths["database"], today=date(2025, 4, 30))
    assert result["months"] == months
    assert len(result["monthly"]) == months
    assert result["grand_total"] == 4.25
    assert result["categories"][0]["total"] == 4.25
    assert not {"expenses", "recipient", "service"}.intersection(result.keys())


def test_expense_delete_and_foreign_key_behavior(paths):
    category_id = add_category("Alltag", "#557A95", None, paths["database"])["category_id"]
    expense_id = insert_sample(paths["database"], category_id=category_id)
    assert get_expense(expense_id, paths["database"])["category_id"] == category_id
    assert delete_expense(expense_id, paths["database"]) is None
    assert get_expense(expense_id, paths["database"]) is None
    with connect(paths["database"]) as connection:
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM expenses").fetchone()[0] == 0


def test_analytics_fills_missing_months_with_zero(paths):
    category_id = add_category("Alltag", "#557A95", 20, paths["database"])["category_id"]
    insert_sample(paths["database"], receipt_date=date(2025, 1, 1), category_id=category_id)
    result = analytics("months", 3, database_path=paths["database"], today=date(2025, 3, 10))
    assert result["monthly"] == [
        {"month": "2025-01", "total": 4.25},
        {"month": "2025-02", "total": 0.0},
        {"month": "2025-03", "total": 0.0},
    ]


def test_corrected_shop_alias_is_persisted(paths):
    from app.shops import normalize_recipient, service_for_recipient
    assert normalize_recipient("REWE Markt GmbH") == "REWE"
    assert service_for_recipient("Entega") == "Energie & Internet"
    assert normalize_recipient("Stadt Groß-Bieberau") == "Stadt Groß-Bieberau"


def test_initialize_migrates_existing_english_categories(paths):
    initialize_database(paths["database"])
    initialize_database(paths["database"])
    with connect(paths["database"]) as connection:
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert {"categories", "expenses"}.issubset(tables)
        assert not {"items", "subcategories", "receipts"}.intersection(tables)
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


def test_database_export_and_import_create_pre_import_backup(paths, tmp_path):
    first_category = add_category("Original", "#457A65", None, paths["database"])["category_id"]
    original_id = insert_expense("Original", "Test", date(2025, 4, 18), 4, first_category, database_path=paths["database"])
    export_path = export_database(tmp_path / "export.sqlite3", paths["database"])
    second_category = add_category("Replacement", "#779A42", None, paths["database"])["category_id"]
    second_id = insert_expense("Replacement", "Test", date(2025, 4, 18), 2, second_category, database_path=paths["database"])
    backup_path = import_database(export_path.read_bytes(), paths["database"], paths["backups"])
    assert get_expense(original_id, paths["database"])["recipient"] == "Original"
    assert get_expense(second_id, paths["database"]) is None
    with connect(backup_path) as connection:
        assert connection.execute("SELECT COUNT(*) FROM expenses").fetchone()[0] == 2


def test_budget_split_percentages_and_category_details(paths):
    food = add_category("Lebensmittel", "#22AA55", 100, paths["database"])
    utilities = add_category("Energie", "#CC8844", None, paths["database"])
    insert_expense("REWE", "Lebensmitteleinkauf", date(2025, 6, 2), 125, food["category_id"], database_path=paths["database"])
    insert_expense("ALDI", "Lebensmitteleinkauf", date(2025, 6, 3), 25, food["category_id"], database_path=paths["database"])
    insert_expense("Entega", "Strom", date(2025, 6, 4), 50, utilities["category_id"], database_path=paths["database"])
    overview = analytics("month", year=2025, month=6, database_path=paths["database"])
    food_row = next(row for row in overview["categories"] if row["category_id"] == food["category_id"])
    no_budget = next(row for row in overview["categories"] if row["category_id"] == utilities["category_id"])
    assert food_row["period_budget"] == 100
    assert food_row["within_budget"] == 100 and food_row["over_budget"] == 50
    assert food_row["percentage"] == 75
    assert no_budget["budget_status"] == "no_budget" and no_budget["within_budget"] == 50
    detail = category_analytics(food["category_id"], "month", year=2025, month=6, database_path=paths["database"])
    assert detail["total"] == 150
    assert len(detail["expenses"]) == 2
    assert detail["breakdowns"]["recipients"][0] == {"name": "REWE", "total": 125, "percentage": 83.33}
    assert "image_file_path" not in detail["expenses"][0]


def test_ytd_and_historical_month_periods(paths):
    category_id = add_category("Wohnen", "#447788", 80, paths["database"])["category_id"]
    insert_expense("Stadt", "Gebühr", date(2024, 1, 4), 10, category_id, database_path=paths["database"])
    insert_expense("Stadt", "Gebühr", date(2024, 3, 4), 15, category_id, database_path=paths["database"])
    insert_expense("Stadt", "Gebühr", date(2023, 3, 4), 99, category_id, database_path=paths["database"])
    ytd = analytics("ytd", year=2024, database_path=paths["database"], today=date(2025, 1, 1))
    march = analytics("month", year=2024, month=3, database_path=paths["database"])
    assert ytd["grand_total"] == 25 and ytd["budget_months"] == 12
    assert march["grand_total"] == 15 and len(march["monthly"]) == 1


def test_receipt_items_use_foreign_key_cascade(paths):
    category_id = add_category("Alltag", "#557A95", None, paths["database"])["category_id"]
    expense_id = insert_sample(paths["database"], category_id=category_id)
    with connect(paths["database"]) as connection:
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert connection.execute("SELECT category_id FROM expenses WHERE expense_id = ?", (expense_id,)).fetchone()[0] == category_id
    delete_expense(expense_id, paths["database"])
    assert get_expense(expense_id, paths["database"]) is None
    with connect(paths["database"]) as connection:
        assert connection.execute("SELECT COUNT(*) FROM expenses").fetchone()[0] == 0
