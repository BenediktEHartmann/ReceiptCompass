from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

CATEGORIES = (
    "Obst & Gemüse",
    "Milchprodukte & Eier",
    "Fleisch & Fisch",
    "Backwaren",
    "Vorratsschrank",
    "Snacks & Süßigkeiten",
    "Getränke",
    "Haushalt & Reinigung",
    "Körperpflege",
    "Pfand & Rabatte",
    "Sonstiges",
)

CATEGORY_TRANSLATIONS = {
    "Produce": "Obst & Gemüse",
    "Dairy & Eggs": "Milchprodukte & Eier",
    "Meat & Fish": "Fleisch & Fisch",
    "Bakery": "Backwaren",
    "Pantry": "Vorratsschrank",
    "Snacks & Sweets": "Snacks & Süßigkeiten",
    "Beverages": "Getränke",
    "Household & Cleaning": "Haushalt & Reinigung",
    "Personal Care": "Körperpflege",
    "Pfand & Discounts": "Pfand & Rabatte",
    "Other": "Sonstiges",
}


def translate_category(category: str) -> str:
    return CATEGORY_TRANSLATIONS.get(category, category)


def _path_from_env(name: str, default: Path) -> Path:
    value = os.getenv(name)
    path = Path(value).expanduser() if value else default
    return path if path.is_absolute() else PROJECT_ROOT / path


@dataclass(frozen=True)
class Settings:
    database_path: Path
    receipts_dir: Path
    backups_dir: Path
    gemini_api_key: str | None
    gemini_model: str
    app_pin: str | None
    image_retention_days: int
    backup_keep: int
    rclone_remote: str | None
    max_upload_bytes: int
    draft_ttl_minutes: int


def get_settings() -> Settings:
    return Settings(
        database_path=_path_from_env("DATABASE_PATH", PROJECT_ROOT / "data" / "receipts.sqlite3"),
        receipts_dir=_path_from_env("RECEIPTS_DIR", PROJECT_ROOT / "data" / "receipts"),
        backups_dir=_path_from_env("BACKUPS_DIR", PROJECT_ROOT / "backups"),
        gemini_api_key=os.getenv("GEMINI_API_KEY") or None,
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        app_pin=os.getenv("APP_PIN") or None,
        image_retention_days=max(1, int(os.getenv("IMAGE_RETENTION_DAYS", "365"))),
        backup_keep=max(1, int(os.getenv("BACKUP_KEEP", "14"))),
        rclone_remote=os.getenv("RCLONE_REMOTE") or None,
        max_upload_bytes=max(1024, int(os.getenv("MAX_UPLOAD_BYTES", str(12 * 1024 * 1024)))),
        draft_ttl_minutes=max(1, int(os.getenv("DRAFT_TTL_MINUTES", "60"))),
    )
