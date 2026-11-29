from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping

SHOP_ALIASES = {
    "REWE": ("REWE",),
    "ALDI": ("ALDI",),
    "LIDL": ("LIDL",),
    "EDEKA": ("EDEKA",),
    "DM": ("DM", "DM-DROGERIE"),
    "ROSSMANN": ("ROSSMANN",),
    "KAUFLAND": ("KAUFLAND",),
    "PENNY": ("PENNY",),
    "NETTO": ("NETTO",),
}


def shop_alias_key(name: str) -> str:
    normalized = unicodedata.normalize("NFKC", name)
    return re.sub(r"\s+", " ", normalized).strip().casefold()


def normalize_shop(raw_name: str, learned_aliases: Mapping[str, str] | None = None) -> str:
    cleaned = re.sub(r"\s+", " ", raw_name).strip(" -,\t\r\n")
    learned = (learned_aliases or {}).get(shop_alias_key(cleaned))
    if learned:
        return learned
    upper = cleaned.upper()
    for canonical, aliases in SHOP_ALIASES.items():
        if any(re.search(rf"\b{re.escape(alias)}\b", upper) for alias in aliases):
            return canonical
    return cleaned or "Unbekannt"
