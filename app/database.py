from __future__ import annotations

import math
import re
import sqlite3
import tempfile
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from app.config import get_settings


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


def _tables(connection: sqlite3.Connection) -> set[str]:
    return {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def _columns(connection: sqlite3.Connection, table: str) -> set[str]:
    return {row[1] for row in connection.execute(f'PRAGMA table_info("{table}")')}


def _fallback_color(index: int) -> str:
    return ("#557A95", "#6B8E23", "#B56576", "#8A6FA8", "#C47F17")[index % 5]


def _validate_category_values(name: str, color: str, monthly_budget: float | None) -> tuple[str, str, float | None]:
    name = name.strip()
    if not name:
        raise ValueError("Der Kategoriename darf nicht leer sein.")
    if not isinstance(color, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", color):
        raise ValueError("Die Farbe muss ein Hex-Farbcode im Format #RRGGBB sein.")
    budget = float(monthly_budget) if monthly_budget is not None else None
    if budget is not None and (not math.isfinite(budget) or budget < 0):
        raise ValueError("Das Monatsbudget muss eine endliche Zahl ab 0 sein.")
    return name, color.upper(), budget


def _iso_expense_date(expense_date: date | str) -> str:
    if isinstance(expense_date, datetime):
        raise ValueError("Das Datum muss im Format YYYY-MM-DD angegeben werden.")
    value = expense_date.isoformat() if isinstance(expense_date, date) else expense_date
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("Das Datum muss im Format YYYY-MM-DD angegeben werden.")
    try:
        date.fromisoformat(value)
    except ValueError as error:
        raise ValueError("Das Datum ist ungültig.") from error
    return value


def initialize_database(database_path: Path | None = None) -> None:
    with connect(database_path) as connection:
        tables = _tables(connection)
        expected_category_columns = {"category_id", "name", "color", "monthly_budget", "created_at"}
        if "categories" in tables and not expected_category_columns.issubset(_columns(connection, "categories")):
            if "legacy_categories" not in tables:
                connection.execute('ALTER TABLE categories RENAME TO legacy_categories')
            tables = _tables(connection)

        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS categories (
                category_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                color TEXT NOT NULL CHECK (length(color) = 7 AND substr(color, 1, 1) = '#' AND substr(color, 2) NOT GLOB '*[^0-9A-Fa-f]*'),
                monthly_budget REAL CHECK (monthly_budget IS NULL OR monthly_budget >= 0),
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS expenses (
                expense_id INTEGER PRIMARY KEY AUTOINCREMENT,
                recipient TEXT NOT NULL,
                service TEXT NOT NULL,
                date TEXT NOT NULL,
                cost REAL NOT NULL,
                category_id INTEGER,
                image_file_path TEXT,
                added_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id) REFERENCES categories(category_id) ON DELETE SET NULL
            );
            CREATE INDEX IF NOT EXISTS idx_expenses_date ON expenses(date);
            CREATE INDEX IF NOT EXISTS idx_expenses_category ON expenses(category_id);
            """
        )

        if "legacy_categories" in tables:
            old_columns = _columns(connection, "legacy_categories")
            name_column = next((name for name in ("name", "category", "title") if name in old_columns), None)
            if name_column:
                color_column = next((name for name in ("color", "colour") if name in old_columns), None)
                budget_column = next((name for name in ("monthly_budget", "budget") if name in old_columns), None)
                for index, row in enumerate(connection.execute("SELECT * FROM legacy_categories").fetchall()):
                    name = str(row[name_column] or "").strip()
                    if not name:
                        continue
                    color = row[color_column] if color_column else _fallback_color(index)
                    if not isinstance(color, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", color):
                        color = _fallback_color(index)
                    budget = row[budget_column] if budget_column else None
                    try:
                        budget = float(budget) if budget is not None else None
                        if budget is not None and (budget < 0 or budget != budget):
                            budget = None
                    except (TypeError, ValueError):
                        budget = None
                    connection.execute(
                        "INSERT OR IGNORE INTO categories (name, color, monthly_budget) VALUES (?, ?, ?)",
                        (name, color, budget),
                    )

        tables = _tables(connection)
        if "receipts" in tables:
            receipt_columns = _columns(connection, "receipts")
            id_column = next((name for name in ("receipt_id", "expense_id", "id") if name in receipt_columns), None)
            recipient_column = next((name for name in ("recipient", "shop", "company", "business") if name in receipt_columns), None)
            date_column = next((name for name in ("date", "receipt_date", "purchase_date") if name in receipt_columns), None)
            cost_column = next((name for name in ("cost", "total", "total_cost", "amount") if name in receipt_columns), None)
            if recipient_column and date_column and cost_column:
                old_items = connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='items'").fetchone()
                items_by_receipt: dict[object, list[str]] = {}
                if old_items:
                    item_columns = _columns(connection, "items")
                    if "receipt_id" in item_columns and "category" in item_columns:
                        for item in connection.execute("SELECT receipt_id, category FROM items"):
                            items_by_receipt.setdefault(item[0], []).append(str(item[1]))
                for row in connection.execute("SELECT * FROM receipts").fetchall():
                    recipient = str(row[recipient_column] or "Unbekannt").strip() or "Unbekannt"
                    service_column = next((name for name in ("service", "description") if name in receipt_columns), None)
                    service = str(row[service_column] or "Importierte Ausgabe").strip() if service_column else "Importierte Ausgabe"
                    category_id = None
                    legacy_names = set(items_by_receipt.get(row[id_column], [])) if id_column else set()
                    if len(legacy_names) == 1:
                        name = next(iter(legacy_names)).strip()
                        if name:
                            connection.execute(
                                "INSERT OR IGNORE INTO categories (name, color) VALUES (?, ?)",
                                (name, _fallback_color(len(_tables(connection)))),
                            )
                            found = connection.execute("SELECT category_id FROM categories WHERE name = ?", (name,)).fetchone()
                            category_id = found[0] if found else None
                    image_column = "image_file_path" if "image_file_path" in receipt_columns else None
                    added_column = "added_at" if "added_at" in receipt_columns else None
                    connection.execute(
                        """INSERT INTO expenses (recipient, service, date, cost, category_id, image_file_path, added_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        (recipient, service or "Importierte Ausgabe", str(row[date_column]), float(row[cost_column]),
                         category_id, row[image_column] if image_column else None,
                         row[added_column] if added_column and row[added_column] else datetime.now(timezone.utc).isoformat()),
                    )
            connection.execute("DROP TABLE receipts")

        for legacy_table in ("items", "subcategories", "shop_aliases", "legacy_categories"):
            if legacy_table in _tables(connection):
                connection.execute(f'DROP TABLE "{legacy_table}"')


def add_category(name: str, color: str, monthly_budget: float | None, database_path: Path | None = None) -> dict:
    name, color, monthly_budget = _validate_category_values(name, color, monthly_budget)
    with connect(database_path) as connection:
        cursor = connection.execute(
            "INSERT INTO categories (name, color, monthly_budget) VALUES (?, ?, ?)",
            (name.strip(), color.upper(), monthly_budget),
        )
        row = connection.execute("SELECT * FROM categories WHERE category_id = ?", (cursor.lastrowid,)).fetchone()
    return dict(row)


def list_categories(database_path: Path | None = None) -> list[dict]:
    with connect(database_path) as connection:
        return [dict(row) for row in connection.execute("SELECT * FROM categories ORDER BY name COLLATE NOCASE")]


def update_category(category_id: int, name: str, color: str, monthly_budget: float | None, database_path: Path | None = None) -> dict | None:
    name, color, monthly_budget = _validate_category_values(name, color, monthly_budget)
    with connect(database_path) as connection:
        result = connection.execute(
            "UPDATE categories SET name = ?, color = ?, monthly_budget = ? WHERE category_id = ?",
            (name.strip(), color.upper(), monthly_budget, category_id),
        )
        if not result.rowcount:
            return None
        return dict(connection.execute("SELECT * FROM categories WHERE category_id = ?", (category_id,)).fetchone())


def delete_category(category_id: int, uncategorize: bool = False, database_path: Path | None = None) -> str:
    with connect(database_path) as connection:
        count = connection.execute("SELECT COUNT(*) FROM expenses WHERE category_id = ?", (category_id,)).fetchone()[0]
        if count and not uncategorize:
            return "in_use"
        result = connection.execute("DELETE FROM categories WHERE category_id = ?", (category_id,))
        return "deleted" if result.rowcount else "missing"


def insert_expense(recipient: str, service: str, expense_date: date | str, cost: float,
                   category_id: int | None, image_file_path: str | None = None,
                   database_path: Path | None = None) -> int:
    amount = float(cost)
    if not math.isfinite(amount):
        raise ValueError("Die Endkosten müssen eine endliche Zahl sein.")
    expense_day = _iso_expense_date(expense_date)
    if not recipient.strip() or not service.strip():
        raise ValueError("Zahlungsempfänger und Leistung dürfen nicht leer sein.")
    with connect(database_path) as connection:
        cursor = connection.execute(
            """INSERT INTO expenses (recipient, service, date, cost, category_id, image_file_path, added_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (recipient.strip(), service.strip(), expense_day, round(amount, 2), category_id, image_file_path,
             datetime.now(timezone.utc).replace(microsecond=0).isoformat()),
        )
        return int(cursor.lastrowid)


def get_expense(expense_id: int, database_path: Path | None = None) -> dict | None:
    with connect(database_path) as connection:
        row = connection.execute(
            """SELECT e.*, c.name AS category_name, c.color AS category_color
               FROM expenses e LEFT JOIN categories c USING (category_id) WHERE expense_id = ?""",
            (expense_id,),
        ).fetchone()
        return dict(row) if row else None


def list_expenses(database_path: Path | None = None) -> list[dict]:
    with connect(database_path) as connection:
        rows = connection.execute(
            """SELECT e.expense_id, e.recipient, e.service, e.date, e.cost, e.category_id,
                      c.name AS category_name, c.color AS category_color,
                      e.image_file_path IS NOT NULL AS image_available, e.added_at
               FROM expenses e LEFT JOIN categories c USING (category_id)
               ORDER BY e.date DESC, e.expense_id DESC"""
        ).fetchall()
        return [{**dict(row), "image_available": bool(row["image_available"])} for row in rows]


def update_expense(expense_id: int, recipient: str, service: str, expense_date: date | str,
                   cost: float, category_id: int | None, database_path: Path | None = None) -> bool:
    amount = float(cost)
    if not math.isfinite(amount):
        raise ValueError("Die Endkosten müssen eine endliche Zahl sein.")
    expense_day = _iso_expense_date(expense_date)
    if not recipient.strip() or not service.strip():
        raise ValueError("Zahlungsempfänger und Leistung dürfen nicht leer sein.")
    with connect(database_path) as connection:
        result = connection.execute(
            """UPDATE expenses SET recipient = ?, service = ?, date = ?, cost = ?, category_id = ?
               WHERE expense_id = ?""",
            (recipient.strip(), service.strip(), expense_day, round(amount, 2), category_id, expense_id),
        )
        return bool(result.rowcount)


def delete_expense(expense_id: int, database_path: Path | None = None) -> str | None:
    with connect(database_path) as connection:
        row = connection.execute("SELECT image_file_path FROM expenses WHERE expense_id = ?", (expense_id,)).fetchone()
        if row is None:
            return None
        image_path = row[0]
        connection.execute("DELETE FROM expenses WHERE expense_id = ?", (expense_id,))
        return image_path


def _period(period: str = "months", months: int = 3, year: int | None = None,
            month: int | None = None, today: date | None = None) -> tuple[date, date, int, list[str]]:
    current = today or date.today()
    if period == "month":
        selected_year, selected_month = year or current.year, month or current.month
        start = date(selected_year, selected_month, 1)
        end = date(selected_year + (selected_month == 12), selected_month % 12 + 1, 1)
        keys = [start.strftime("%Y-%m")]
        return start, end, 1, keys
    if period == "ytd":
        selected_year = year or current.year
        start = date(selected_year, 1, 1)
        if selected_year == current.year:
            end = current + timedelta(days=1)
            elapsed = current.month
            keys = [f"{selected_year}-{number:02d}" for number in range(1, current.month + 1)]
        else:
            end = date(selected_year + 1, 1, 1)
            elapsed = 12
            keys = [f"{selected_year}-{number:02d}" for number in range(1, 13)]
        return start, end, elapsed, keys
    if period != "months" or not 1 <= months <= 12:
        raise ValueError("Zeitraum muss months (1–12), ytd oder month sein.")
    first_month = current.month - months + 1
    start_year = current.year + (first_month - 1) // 12
    start_month = (first_month - 1) % 12 + 1
    start = date(start_year, start_month, 1)
    end = date(current.year + (current.month == 12), current.month % 12 + 1, 1)
    keys: list[str] = []
    year_cursor, month_cursor = start.year, start.month
    for _ in range(months):
        keys.append(f"{year_cursor:04d}-{month_cursor:02d}")
        year_cursor, month_cursor = (year_cursor + 1, 1) if month_cursor == 12 else (year_cursor, month_cursor + 1)
    return start, end, months, keys


def analytics(period: str = "months", months: int = 3, year: int | None = None,
              month: int | None = None, database_path: Path | None = None,
              today: date | None = None) -> dict:
    start, end, budget_months, month_keys = _period(period, months, year, month, today)
    with connect(database_path) as connection:
        category_rows = connection.execute(
            """SELECT c.category_id, c.name, c.color, c.monthly_budget, COALESCE(SUM(e.cost), 0) AS total
               FROM categories c LEFT JOIN expenses e ON e.category_id = c.category_id AND e.date >= ? AND e.date < ?
               GROUP BY c.category_id ORDER BY c.name COLLATE NOCASE""", (start.isoformat(), end.isoformat())
        ).fetchall()
        uncategorized = connection.execute(
            "SELECT COALESCE(SUM(cost), 0) FROM expenses WHERE category_id IS NULL AND date >= ? AND date < ?",
            (start.isoformat(), end.isoformat()),
        ).fetchone()[0]
        total_row = connection.execute(
            "SELECT COALESCE(SUM(cost), 0) FROM expenses WHERE date >= ? AND date < ?",
            (start.isoformat(), end.isoformat()),
        ).fetchone()[0]
        month_rows = connection.execute(
            "SELECT substr(date, 1, 7) AS month, ROUND(SUM(cost), 2) AS total FROM expenses WHERE date >= ? AND date < ? GROUP BY month",
            (start.isoformat(), end.isoformat()),
        ).fetchall()
    summaries = []
    for row in category_rows:
        total = round(float(row["total"] or 0), 2)
        budget = round(float(row["monthly_budget"] * budget_months), 2) if row["monthly_budget"] is not None else None
        summaries.append({
            "category_id": row["category_id"], "name": row["name"], "color": row["color"],
            "monthly_budget": row["monthly_budget"], "total": total, "period_budget": budget,
            "within_budget": round(max(0.0, min(total, budget if budget is not None else max(total, 0))), 2),
            "over_budget": round(max(0.0, total - budget), 2) if budget is not None else 0.0,
            "remaining_budget": round(budget - total, 2) if budget is not None else None,
            "budget_status": "no_budget" if budget is None else ("over" if total > budget else "within"),
            "percentage": round(total / float(total_row) * 100, 2) if total_row else 0.0,
        })
    if uncategorized:
        total = round(float(uncategorized), 2)
        summaries.append({"category_id": None, "name": "Unkategorisiert", "color": "#9CA3AF",
                          "monthly_budget": None, "total": total, "period_budget": None,
                          "within_budget": max(total, 0), "over_budget": 0.0,
                          "remaining_budget": None, "budget_status": "no_budget",
                          "percentage": round(total / float(total_row) * 100, 2) if total_row else 0.0})
    month_totals = {row["month"]: float(row["total"] or 0) for row in month_rows}
    monthly = [{"month": key, "total": round(month_totals.get(key, 0.0), 2)} for key in month_keys]
    return {"period": period, "months": budget_months, "from": start.isoformat(),
            "to": (end - timedelta(days=1)).isoformat(),
            "budget_months": budget_months, "grand_total": round(float(total_row or 0), 2),
            "monthly": monthly, "categories": summaries}


def category_analytics(category_id: int, period: str = "months", months: int = 3,
                       year: int | None = None, month: int | None = None,
                       database_path: Path | None = None, today: date | None = None) -> dict | None:
    start, end, budget_months, month_keys = _period(period, months, year, month, today)
    with connect(database_path) as connection:
        category = connection.execute("SELECT * FROM categories WHERE category_id = ?", (category_id,)).fetchone()
        if category is None:
            return None
        expenses = [dict(row) for row in connection.execute(
            "SELECT expense_id, recipient, service, date, cost, category_id, image_file_path, added_at FROM expenses "
            "WHERE category_id = ? AND date >= ? AND date < ? ORDER BY date DESC, expense_id DESC",
            (category_id, start.isoformat(), end.isoformat()),
        )]
    total = round(sum(float(row["cost"]) for row in expenses), 2)
    grouped: dict[str, dict[str, float]] = {"recipients": {}, "services": {}}
    for row in expenses:
        for key, value in (("recipients", row["recipient"]), ("services", row["service"])):
            grouped[key][value] = grouped[key].get(value, 0.0) + float(row["cost"])
    breakdowns = {
        key: [{"name": name, "total": round(amount, 2), "percentage": round(amount / total * 100, 2) if total else 0.0}
              for name, amount in sorted(values.items(), key=lambda item: (-item[1], item[0]))]
        for key, values in grouped.items()
    }
    monthly = {key: 0.0 for key in month_keys}
    for row in expenses:
        key = row["date"][:7]
        if key in monthly:
            monthly[key] += float(row["cost"])
    budget = round(float(category["monthly_budget"] * budget_months), 2) if category["monthly_budget"] is not None else None
    for row in expenses:
        row["image_available"] = bool(row["image_file_path"])
        row.pop("image_file_path", None)
    return {"category": dict(category), "total": total, "period_budget": budget,
            "remaining_budget": round(budget - total, 2) if budget is not None else None,
            "budget_status": "no_budget" if budget is None else ("over" if total > budget else "within"),
            "breakdowns": breakdowns, "monthly": [{"month": key, "total": round(value, 2)} for key, value in monthly.items()],
            "expenses": expenses, "from": start.isoformat(), "to": (end - timedelta(days=1)).isoformat()}


def export_database(destination: Path, database_path: Path | None = None) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with connect(database_path) as source, closing(sqlite3.connect(destination)) as backup:
        source.backup(backup)
    return destination


def import_database(database_bytes: bytes, database_path: Path | None = None,
                    backups_dir: Path | None = None) -> Path:
    settings = get_settings()
    target_path = database_path or settings.database_path
    target_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(prefix="expense-import-", suffix=".sqlite3", dir=target_path.parent, delete=False) as temporary:
            temporary.write(database_bytes)
            temporary_path = Path(temporary.name)
        with closing(sqlite3.connect(f"{temporary_path.as_uri()}?mode=ro", uri=True)) as incoming:
            try:
                integrity = incoming.execute("PRAGMA quick_check").fetchone()
                tables = {row[0] for row in incoming.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            except sqlite3.DatabaseError as error:
                raise ValueError("Die Datenbankdatei ist beschädigt.") from error
            if integrity is None or integrity[0] != "ok":
                raise ValueError("Die Datenbankdatei ist beschädigt.")
            if not {"categories", "expenses"}.issubset(tables):
                raise ValueError("Die Datei enthält keine unterstützte Ausgaben-Datenbank.")
            required_columns = {
                "categories": {"category_id", "name", "color", "monthly_budget", "created_at"},
                "expenses": {"expense_id", "recipient", "service", "date", "cost", "category_id", "image_file_path", "added_at"},
            }
            if any(not columns.issubset(_columns(incoming, table)) for table, columns in required_columns.items()):
                raise ValueError("Die Datei enthält keine unterstützte Ausgaben-Datenbank.")
            if incoming.execute("PRAGMA foreign_key_check").fetchone() is not None:
                raise ValueError("Die Datenbank enthält ungültige Kategorien-Verknüpfungen.")
            backup_dir = backups_dir or settings.backups_dir
            backup_dir.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            backup_path = backup_dir / f"expenses-before-import-{stamp}.sqlite3"
            with connect(target_path) as current, closing(sqlite3.connect(backup_path)) as backup:
                current.backup(backup)
            with closing(sqlite3.connect(f"{temporary_path.as_uri()}?mode=ro", uri=True)) as source, connect(target_path) as destination:
                source.backup(destination)
        initialize_database(target_path)
        return backup_path
    finally:
        if temporary_path:
            temporary_path.unlink(missing_ok=True)
