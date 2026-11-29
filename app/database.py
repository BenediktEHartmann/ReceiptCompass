from __future__ import annotations

import sqlite3
import tempfile
from contextlib import closing, contextmanager
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Iterator

from app.config import CATEGORY_TRANSLATIONS, get_settings, translate_category
from app.shops import shop_alias_key


class DatabaseConnection(sqlite3.Connection):
    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()


def connect(database_path: Path | None = None) -> sqlite3.Connection:
    path = database_path or get_settings().database_path
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=30, factory=DatabaseConnection)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database(database_path: Path | None = None) -> None:
    with connect(database_path) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS receipts (
                receipt_id INTEGER PRIMARY KEY AUTOINCREMENT,
                shop TEXT NOT NULL,
                receipt_date TEXT NOT NULL,
                total REAL NOT NULL,
                image_file_path TEXT,
                added_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS items (
                item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                receipt_id INTEGER NOT NULL,
                item_name TEXT NOT NULL,
                price REAL NOT NULL,
                category TEXT NOT NULL,
                FOREIGN KEY (receipt_id) REFERENCES receipts(receipt_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS shop_aliases (
                alias_key TEXT PRIMARY KEY,
                alias TEXT NOT NULL,
                canonical_shop TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_receipts_date ON receipts(receipt_date);
            CREATE INDEX IF NOT EXISTS idx_items_receipt ON items(receipt_id);
            """
        )
        for old_category, category in CATEGORY_TRANSLATIONS.items():
            connection.execute(
                "UPDATE items SET category = ? WHERE category = ?", (category, old_category)
            )


def export_database(destination: Path, database_path: Path | None = None) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with connect(database_path) as source, closing(sqlite3.connect(destination)) as backup:
        source.backup(backup)
    return destination


def import_database(
    database_bytes: bytes,
    database_path: Path | None = None,
    backups_dir: Path | None = None,
) -> Path:
    settings = get_settings()
    target_path = database_path or settings.database_path
    target_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix="receipt-import-", suffix=".sqlite3", dir=target_path.parent, delete=False
        ) as temporary:
            temporary.write(database_bytes)
            temporary_path = Path(temporary.name)

        readonly_uri = f"{temporary_path.as_uri()}?mode=ro"
        with closing(sqlite3.connect(readonly_uri, uri=True)) as incoming:
            try:
                integrity = incoming.execute("PRAGMA quick_check").fetchall()
            except sqlite3.DatabaseError as error:
                raise ValueError("Die Datenbankdatei ist beschädigt.") from error
            if not integrity or any(row[0] != "ok" for row in integrity):
                raise ValueError("Die Datenbankdatei ist beschädigt.")
            tables = {
                row[0]
                for row in incoming.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                )
            }
            if not {"receipts", "items"}.issubset(tables):
                raise ValueError("Die Datei enthält keine Beleg-Kompass-Datenbank.")
            required_columns = {
                "receipts": {"receipt_id", "shop", "receipt_date", "total", "image_file_path", "added_at"},
                "items": {"item_id", "receipt_id", "item_name", "price", "category"},
            }
            for table, required in required_columns.items():
                columns = {
                    row[1] for row in incoming.execute(f"PRAGMA table_info({table})")
                }
                if not required.issubset(columns):
                    raise ValueError("Die Datei enthält keine unterstützte Beleg-Kompass-Datenbank.")
            if incoming.execute("PRAGMA foreign_key_check").fetchone() is not None:
                raise ValueError("Die Datenbank enthält ungültige Artikelverknüpfungen.")

            backup_dir = backups_dir or settings.backups_dir
            backup_dir.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            backup_path = backup_dir / f"receipts-before-import-{stamp}.sqlite3"
            with connect(target_path) as current, closing(sqlite3.connect(backup_path)) as backup:
                current.backup(backup)
            with closing(sqlite3.connect(readonly_uri, uri=True)) as source:
                with connect(target_path) as destination:
                    source.backup(destination)
        initialize_database(target_path)
        return backup_path
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def insert_receipt(
    shop: str,
    receipt_date: date,
    items: list[dict],
    image_file_path: str | None,
    database_path: Path | None = None,
    shop_alias: str | None = None,
) -> int:
    total = round(sum(float(item["price"]) for item in items), 2)
    added_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    with connect(database_path) as connection:
        cursor = connection.execute(
            """INSERT INTO receipts (shop, receipt_date, total, image_file_path, added_at)
               VALUES (?, ?, ?, ?, ?)""",
            (shop, receipt_date.isoformat(), total, image_file_path, added_at),
        )
        receipt_id = int(cursor.lastrowid)
        connection.executemany(
            """INSERT INTO items (receipt_id, item_name, price, category)
               VALUES (?, ?, ?, ?)""",
            [
                (
                    receipt_id,
                    item["item_name"],
                    float(item["price"]),
                    translate_category(item["category"]),
                )
                for item in items
            ],
        )
        if shop_alias and shop_alias_key(shop_alias) != shop_alias_key(shop):
            connection.execute(
                """INSERT INTO shop_aliases (alias_key, alias, canonical_shop)
                   VALUES (?, ?, ?)
                   ON CONFLICT(alias_key) DO UPDATE SET
                       alias = excluded.alias,
                       canonical_shop = excluded.canonical_shop""",
                (shop_alias_key(shop_alias), shop_alias.strip(), shop),
            )
    return receipt_id


def get_shop_aliases(database_path: Path | None = None) -> dict[str, str]:
    with connect(database_path) as connection:
        rows = connection.execute(
            "SELECT alias_key, canonical_shop FROM shop_aliases"
        ).fetchall()
    return {row["alias_key"]: row["canonical_shop"] for row in rows}


def list_shops(database_path: Path | None = None) -> list[str]:
    with connect(database_path) as connection:
        rows = connection.execute(
            """SELECT shop AS name FROM receipts
               UNION SELECT canonical_shop AS name FROM shop_aliases
               ORDER BY name COLLATE NOCASE"""
        ).fetchall()
    return [row["name"] for row in rows]


def get_receipt(receipt_id: int, database_path: Path | None = None) -> dict | None:
    with connect(database_path) as connection:
        receipt = connection.execute(
            "SELECT * FROM receipts WHERE receipt_id = ?", (receipt_id,)
        ).fetchone()
        if receipt is None:
            return None
        result = dict(receipt)
        result["items"] = [
            dict(row)
            for row in connection.execute(
                "SELECT item_id, item_name, price, category FROM items WHERE receipt_id = ? ORDER BY item_id",
                (receipt_id,),
            )
        ]
    return result


def list_receipts(database_path: Path | None = None) -> list[dict]:
    with connect(database_path) as connection:
        rows = connection.execute(
            "SELECT receipt_id, shop, receipt_date, total, "
            "image_file_path IS NOT NULL AS image_available, added_at "
            "FROM receipts ORDER BY receipt_date DESC, receipt_id DESC"
        ).fetchall()
    return [
        {**dict(row), "image_available": bool(row["image_available"])}
        for row in rows
    ]


def delete_receipt(receipt_id: int, database_path: Path | None = None) -> str | None:
    with connect(database_path) as connection:
        row = connection.execute(
            "SELECT image_file_path FROM receipts WHERE receipt_id = ?", (receipt_id,)
        ).fetchone()
        if row is None:
            return None
        image_file_path = row["image_file_path"]
        connection.execute("DELETE FROM receipts WHERE receipt_id = ?", (receipt_id,))
    return image_file_path


def analytics(months: int, database_path: Path | None = None, today: date | None = None) -> dict:
    current = today or date.today()
    first_month_number = current.month - months + 1
    start_year = current.year + (first_month_number - 1) // 12
    start_month = (first_month_number - 1) % 12 + 1
    start = date(start_year, start_month, 1)
    end = date(current.year + (current.month == 12), current.month % 12 + 1, 1)
    month_keys: list[str] = []
    year, month = start.year, start.month
    for _ in range(months):
        month_keys.append(f"{year:04d}-{month:02d}")
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)

    with connect(database_path) as connection:
        monthly_rows = connection.execute(
            """SELECT substr(receipt_date, 1, 7) AS period, ROUND(SUM(total), 2) AS total
               FROM receipts WHERE receipt_date >= ? AND receipt_date < ?
               GROUP BY period""",
            (start.isoformat(), end.isoformat()),
        ).fetchall()
        shop_rows = connection.execute(
            """SELECT shop AS name, ROUND(SUM(total), 2) AS total
               FROM receipts WHERE receipt_date >= ? AND receipt_date < ?
               GROUP BY shop ORDER BY total DESC, shop""",
            (start.isoformat(), end.isoformat()),
        ).fetchall()
        category_rows = connection.execute(
            """SELECT items.category AS name, ROUND(SUM(items.price), 2) AS total
               FROM items JOIN receipts USING (receipt_id)
               WHERE receipts.receipt_date >= ? AND receipts.receipt_date < ?
               GROUP BY items.category ORDER BY total DESC, items.category""",
            (start.isoformat(), end.isoformat()),
        ).fetchall()

    month_totals = {row["period"]: float(row["total"] or 0) for row in monthly_rows}
    monthly = [{"month": key, "total": month_totals.get(key, 0.0)} for key in month_keys]
    shops = [{"name": row["name"], "total": float(row["total"] or 0)} for row in shop_rows]
    categories = [{"name": row["name"], "total": float(row["total"] or 0)} for row in category_rows]
    return {
        "months": months,
        "from": start.isoformat(),
        "to": (end.fromordinal(end.toordinal() - 1)).isoformat(),
        "grand_total": round(sum(row["total"] for row in monthly), 2),
        "monthly": monthly,
        "shops": shops,
        "categories": categories,
    }


@contextmanager
def open_database(database_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    connection = connect(database_path)
    try:
        yield connection
    finally:
        connection.close()
