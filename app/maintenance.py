from __future__ import annotations

import argparse
import sqlite3
import subprocess
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.config import get_settings
from app.database import connect, initialize_database


def cleanup_images(
    database_path: Path | None = None,
    receipts_dir: Path | None = None,
    retention_days: int | None = None,
    now: datetime | None = None,
) -> int:
    settings = get_settings()
    db_path = database_path or settings.database_path
    image_dir = (receipts_dir or settings.receipts_dir).resolve()
    days = retention_days if retention_days is not None else settings.image_retention_days
    cutoff = (now or datetime.now(timezone.utc)) - timedelta(days=days)
    cutoff_value = cutoff.replace(microsecond=0).isoformat()
    removed = 0
    with connect(db_path) as connection:
        rows = connection.execute(
            "SELECT expense_id, image_file_path FROM expenses "
            "WHERE image_file_path IS NOT NULL AND julianday(added_at) < julianday(?)",
            (cutoff_value,),
        ).fetchall()
        for row in rows:
            stored_path = Path(row["image_file_path"]).resolve()
            if stored_path.parent != image_dir:
                continue
            stored_path.unlink(missing_ok=True)
            connection.execute(
                "UPDATE expenses SET image_file_path = NULL WHERE expense_id = ?",
                (row["expense_id"],),
            )
            removed += 1
    return removed


def create_backup(
    database_path: Path | None = None,
    backups_dir: Path | None = None,
    keep: int | None = None,
    rclone_remote: str | None = None,
) -> Path:
    settings = get_settings()
    source = database_path or settings.database_path
    destination_dir = backups_dir or settings.backups_dir
    destination_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    destination = destination_dir / f"expenses-{stamp}.sqlite3"
    with closing(sqlite3.connect(source)) as source_connection:
        with closing(sqlite3.connect(destination)) as backup_connection:
            source_connection.backup(backup_connection)
    remote = rclone_remote if rclone_remote is not None else settings.rclone_remote
    if remote:
        subprocess.run(
            ["rclone", "copyto", str(destination), f"{remote.rstrip('/')}/{destination.name}"],
            check=True,
        )
    retention = keep if keep is not None else settings.backup_keep
    backups = sorted(destination_dir.glob("expenses-*.sqlite3"), key=lambda path: path.stat().st_mtime, reverse=True)
    for obsolete in backups[retention:]:
        obsolete.unlink()
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description="Wartung für den Beleg- und Ausgaben-Tracker")
    parser.add_argument("command", choices=("backup", "cleanup-images"))
    args = parser.parse_args()
    settings = get_settings()
    initialize_database(settings.database_path)
    if args.command == "backup":
        print(create_backup())
    else:
        print(f"{cleanup_images()} Belegbilder entfernt.")


if __name__ == "__main__":
    main()
