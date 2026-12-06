from __future__ import annotations

import re
import unicodedata
import json
import os
from collections.abc import Mapping

RECIPIENT_ALIASES = {
    "REWE": ("REWE",), "ALDI": ("ALDI",), "LIDL": ("LIDL",),
    "EDEKA": ("EDEKA",), "DM": ("DM", "DM-DROGERIE"),
    "Rossmann": ("ROSSMANN",), "Kaufland": ("KAUFLAND",),
    "Penny": ("PENNY",), "Netto": ("NETTO",), "Entega": ("ENTEGA",),
}
SERVICE_MAPPING = {
    "REWE": "Lebensmitteleinkauf", "ALDI": "Lebensmitteleinkauf",
    "LIDL": "Lebensmitteleinkauf", "EDEKA": "Lebensmitteleinkauf",
    "KAUFLAND": "Lebensmitteleinkauf", "PENNY": "Lebensmitteleinkauf",
    "NETTO": "Lebensmitteleinkauf", "ENTEGA": "Energie & Internet",
    "DM": "Drogerie", "ROSSMANN": "Drogerie",
}


def shop_alias_key(name: str) -> str:
    normalized = unicodedata.normalize("NFKC", name)
    return re.sub(r"\s+", " ", normalized).strip().casefold()


def normalize_recipient(raw_name: str, learned_aliases: Mapping[str, str] | None = None) -> str:
    cleaned = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", raw_name)).strip(" -,\t\r\n")
    learned = (learned_aliases or {}).get(shop_alias_key(cleaned))
    if learned:
        return learned
    configured = os.getenv("RECIPIENT_ALIASES")
    if configured:
        try:
            aliases = json.loads(configured)
            match = next((canonical for raw, canonical in aliases.items() if shop_alias_key(cleaned) == shop_alias_key(raw)), None)
            if match:
                return str(match).strip()
        except (json.JSONDecodeError, AttributeError):
            pass
    upper = cleaned.upper()
    for canonical, aliases in RECIPIENT_ALIASES.items():
        if any(re.search(rf"\b{re.escape(alias)}\b", upper) for alias in aliases):
            return canonical
    return cleaned or "Unbekannt"


def service_for_recipient(recipient: str) -> str | None:
    mapping = SERVICE_MAPPING.copy()
    configured = os.getenv("RECIPIENT_SERVICE_MAP")
    if configured:
        try:
            overrides = json.loads(configured)
            if isinstance(overrides, dict):
                mapping.update({str(key).upper(): str(value) for key, value in overrides.items()})
        except json.JSONDecodeError:
            pass
    return mapping.get(normalize_recipient(recipient).upper())


def normalize_shop(raw_name: str, learned_aliases: Mapping[str, str] | None = None) -> str:
    return normalize_recipient(raw_name, learned_aliases)
