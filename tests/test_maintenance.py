from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta, timezone

from app.database import add_category, connect, insert_expense
from app.maintenance import cleanup_images, create_backup


def test_cleanup_removes_old_image_but_preserves_receipt(paths):
    old_image = paths["receipts"] / "old.jpg"
    new_image = paths["receipts"] / "new.jpg"
    old_image.write_bytes(b"old")
    new_image.write_bytes(b"new")
    old_id = insert_receipt(
        "REWE", date(2024, 1, 1),
        [{"item_name": "Brot", "price": 2, "category": "Backwaren"}],
        str(old_image), paths["database"],
    )
    new_id = insert_receipt(
        "LIDL", date(2024, 1, 1),
        [{"item_name": "Milch", "price": 1, "category": "Milchprodukte & Eier"}],
        str(new_image), paths["database"],
    )
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    with connect(paths["database"]) as connection:
        connection.execute(
            "UPDATE receipts SET added_at = ? WHERE receipt_id = ?",
            ((now - timedelta(days=366)).isoformat(), old_id),
        )
        connection.execute(
            "UPDATE receipts SET added_at = ? WHERE receipt_id = ?",
            ((now - timedelta(days=364)).isoformat(), new_id),
        )

    assert cleanup_images(paths["database"], paths["receipts"], 365, now) == 1
    assert not old_image.exists()
    assert new_image.exists()
    with connect(paths["database"]) as connection:
        assert connection.execute("SELECT image_file_path FROM receipts WHERE receipt_id = ?", (old_id,)).fetchone()[0] is None
        assert connection.execute("SELECT image_file_path FROM receipts WHERE receipt_id = ?", (new_id,)).fetchone()[0] == str(new_image)
        assert connection.execute("SELECT COUNT(*) FROM items").fetchone()[0] == 2


def test_backup_is_readable_sqlite_copy(paths):
    insert_receipt(
        "EDEKA", date(2025, 1, 2),
        [{"item_name": "Kaffee", "price": -1.25, "category": "Vorratsschrank"}],
        None, paths["database"],
    )
    destination = create_backup(paths["database"], paths["backups"], keep=14)
    with sqlite3.connect(destination) as backup:
        assert backup.execute("SELECT shop, total FROM receipts").fetchone() == ("EDEKA", -1.25)
        assert backup.execute("SELECT price FROM items").fetchone()[0] == -1.25


def test_cleanup_removes_old_image_but_preserves_receipt(paths, monkeypatch):
    monkeypatch.setattr("app.maintenance.get_settings", lambda: type("S", (), {
        "database_path": paths["database"], "receipts_dir": paths["receipts"],
        "image_retention_days": 365, "backups_dir": paths["backups"],
        "backup_keep": 14, "rclone_remote": None,
    })())
    old_image = paths["receipts"] / "old.jpg"
    new_image = paths["receipts"] / "new.jpg"
    old_image.write_bytes(b"old")
    new_image.write_bytes(b"new")
    category_id = add_category("Food", "#557A95", None, paths["database"])["category_id"]
    old_id = insert_expense("REWE", "Einkauf", date(2024, 1, 1), 2, category_id, str(old_image), paths["database"])
    new_id = insert_expense("LIDL", "Einkauf", date(2024, 1, 1), 1, category_id, str(new_image), paths["database"])
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    with connect(paths["database"]) as connection:
        connection.execute("UPDATE expenses SET added_at = ? WHERE expense_id = ?", ((now - timedelta(days=366)).isoformat(), old_id))
        connection.execute("UPDATE expenses SET added_at = ? WHERE expense_id = ?", ((now - timedelta(days=364)).isoformat(), new_id))
    assert cleanup_images(paths["database"], paths["receipts"], 365, now) == 1
    assert not old_image.exists() and new_image.exists()
    with connect(paths["database"]) as connection:
        assert connection.execute("SELECT image_file_path FROM expenses WHERE expense_id = ?", (old_id,)).fetchone()[0] is None
        assert connection.execute("SELECT image_file_path FROM expenses WHERE expense_id = ?", (new_id,)).fetchone()[0] == str(new_image)
        assert connection.execute("SELECT COUNT(*) FROM expenses").fetchone()[0] == 2


def test_backup_is_readable_sqlite_copy(paths):
    category_id = add_category("Food", "#557A95", None, paths["database"])["category_id"]
    insert_expense("EDEKA", "Gutschrift", date(2025, 1, 2), -1.25, category_id, database_path=paths["database"])
    destination = create_backup(paths["database"], paths["backups"], keep=14)
    with sqlite3.connect(destination) as backup:
        assert backup.execute("SELECT recipient, cost FROM expenses").fetchone() == ("EDEKA", -1.25)


def test_backup_rotation_keeps_newest_files(paths):
    category_id = add_category("Food", "#557A95", None, paths["database"])["category_id"]
    insert_expense("REWE", "Einkauf", date.today(), 1, category_id, database_path=paths["database"])
    first = create_backup(paths["database"], paths["backups"], keep=1)
    second = create_backup(paths["database"], paths["backups"], keep=1)
    assert second.exists() and not first.exists()
