from __future__ import annotations

import re

VIN_RE = re.compile(r"^[A-HJ-NPR-Z0-9]{11,17}$", re.I)
IL_PLATE_RE = re.compile(r"^\d{5,8}$")
EU_PLATE_RE = re.compile(r"^[A-Z0-9]{4,10}$", re.I)


def digits_only(value: str) -> str:
    return "".join(ch for ch in value if ch.isdigit())


def alnum(value: str) -> str:
    return "".join(ch for ch in value.upper() if ch.isalnum())


def format_il_plate(raw: str) -> str:
    d = digits_only(raw)
    if len(d) == 8:
        return f"{d[:3]}-{d[3:5]}-{d[5:]}"
    if len(d) == 7:
        return f"{d[:2]}-{d[2:5]}-{d[5:]}"
    if len(d) == 6:
        return f"{d[:2]}-{d[2:5]}-{d[5:]}"
    return d


def plate_int(raw: str) -> int | None:
    d = digits_only(raw)
    if not d:
        return None
    try:
        return int(d)
    except ValueError:
        return None


def detect_query(raw: str) -> tuple[str, str, str]:
    """Return (normalized, query_type, guessed_country)."""
    compact = alnum(raw)
    digits = digits_only(raw)

    if VIN_RE.match(compact) and len(compact) >= 17:
        return compact.upper(), "vin", "US"
    if IL_PLATE_RE.match(digits) and not re.search(r"[A-Za-z]", compact):
        return digits, "plate", "IL"
    if EU_PLATE_RE.match(compact) and re.search(r"[A-Z]", compact):
        return compact.upper(), "plate", "EU"
    if len(compact) >= 11 and VIN_RE.match(compact):
        return compact.upper(), "vin", "US"
    if digits:
        return digits, "plate", "IL"
    return compact, "unknown", "AUTO"
