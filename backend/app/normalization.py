from __future__ import annotations

import re
import unicodedata


_WHITESPACE_RE = re.compile(r"\s+")


def normalize_card_name(name: str) -> str:
    """
    Normalize user-provided card names before Scryfall lookup.

    Goals:
    - collapse whitespace
    - normalize unicode (accent folding)
    - normalize common punctuation variants
    - preserve split-card delimiter `//` semantics
    """
    if name is None:
        return ""

    s = str(name).strip()
    if not s:
        return ""

    # Normalize unicode (e.g., curly quotes, accents).
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))

    # Standardize apostrophes/quotes/dashes that often show up in exports.
    s = (
        s.replace("’", "'")
        .replace("“", '"')
        .replace("”", '"')
        .replace("–", "-")
        .replace("—", "—")  # keep em dash, but normalize surrounding spaces later
    )

    # Normalize split delimiter spacing: "Fire//Ice" -> "Fire // Ice"
    s = re.sub(r"\s*//\s*", " // ", s)

    # Collapse all whitespace.
    s = _WHITESPACE_RE.sub(" ", s).strip()

    return s


def normalize_set_code(set_code: str | None) -> str | None:
    if not set_code:
        return None
    s = str(set_code).strip().lower()
    return s or None


def normalize_collector_number(collector_number: str | None) -> str | None:
    if not collector_number:
        return None
    s = str(collector_number).strip()
    return s or None

