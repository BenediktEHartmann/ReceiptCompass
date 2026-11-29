from __future__ import annotations

from pathlib import Path

import pytest

from app.config import Settings
from app.database import initialize_database


@pytest.fixture
def paths(tmp_path: Path) -> dict[str, Path]:
    database_path = tmp_path / "test.sqlite3"
    receipts_dir = tmp_path / "receipts"
    receipts_dir.mkdir()
    initialize_database(database_path)
    return {"database": database_path, "receipts": receipts_dir, "backups": tmp_path / "backups"}


@pytest.fixture
def settings(paths: dict[str, Path]) -> Settings:
    return Settings(
        database_path=paths["database"],
        receipts_dir=paths["receipts"],
        backups_dir=paths["backups"],
        gemini_api_key="test-key-never-render",
        gemini_model="gemini-test",
        app_pin=None,
        image_retention_days=365,
        backup_keep=14,
        rclone_remote=None,
        max_upload_bytes=1024 * 1024,
        draft_ttl_minutes=60,
    )
