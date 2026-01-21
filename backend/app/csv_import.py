from __future__ import annotations

import csv
import io
from collections import defaultdict
from typing import Dict, List, Tuple

from .normalization import (
    normalize_card_name,
    normalize_collector_number,
    normalize_set_code,
)
from .schemas import CollectionRow, RowError


_REQUIRED_ALIASES = {
    "name": {"card name", "name", "card", "cardname", "card_name"},
    "quantity": {"quantity", "qty", "count", "amount", "number"},
}

_OPTIONAL_ALIASES = {
    "set_code": {"set code", "set", "set_code", "setcode", "edition"},
    "collector_number": {
        "collector number",
        "collector no",
        "collector #",
        "collector_number",
        "number in set",
    },
}


def _lower(s: str) -> str:
    return s.strip().lower()


def _resolve_headers(fieldnames: List[str]) -> Dict[str, str]:
    """
    Map canonical fields -> actual CSV header names.
    Raises ValueError if required headers not found.
    """
    if not fieldnames:
        raise ValueError("CSV appears to have no header row.")

    normalized = {_lower(h): h for h in fieldnames if h is not None}

    mapping: Dict[str, str] = {}

    def find_one(aliases: set[str]) -> str | None:
        for a in aliases:
            if a in normalized:
                return normalized[a]
        return None

    name_h = find_one(_REQUIRED_ALIASES["name"])
    qty_h = find_one(_REQUIRED_ALIASES["quantity"])
    if not name_h or not qty_h:
        raise ValueError(
            "CSV must include at minimum 'Card Name' and 'Quantity' columns "
            f"(detected headers: {fieldnames})."
        )

    mapping["name"] = name_h
    mapping["quantity"] = qty_h

    set_h = find_one(_OPTIONAL_ALIASES["set_code"])
    cn_h = find_one(_OPTIONAL_ALIASES["collector_number"])
    if set_h:
        mapping["set_code"] = set_h
    if cn_h:
        mapping["collector_number"] = cn_h

    return mapping


def parse_collection_csv(csv_bytes: bytes) -> Tuple[List[CollectionRow], List[RowError]]:
    """
    Parse and validate a CSV file. Returns (rows, errors).

    Notes:
    - Quantity parsing errors are captured per-row and do not abort the whole import.
    - Duplicates are NOT aggregated here; aggregation happens separately so we can preserve
      row_number for useful error messages.
    """
    text = csv_bytes.decode("utf-8-sig", errors="replace")
    buf = io.StringIO(text)
    reader = csv.DictReader(buf)

    mapping = _resolve_headers(reader.fieldnames or [])

    rows: List[CollectionRow] = []
    errors: List[RowError] = []

    def sanitize_raw(d: Dict) -> Dict:
        """
        csv.DictReader can produce {None: [...]} when a row has more columns than headers.
        Pydantic models expect string keys for `raw`, so we normalize keys and preserve extras.
        """
        out: Dict[str, object] = {}
        extras = []
        for k, v in (d or {}).items():
            if k is None:
                # Extra fields beyond header
                if isinstance(v, list):
                    extras.extend(v)
                else:
                    extras.append(v)
                continue
            out[str(k)] = v
        if extras:
            out["_extra"] = extras
        return out

    for i, raw in enumerate(reader, start=2):  # header is row 1
        # Skip fully empty rows (common trailing newline in CSV exports).
        if raw and all((v is None or str(v).strip() == "") for v in raw.values()):
            continue

        raw_name = (raw.get(mapping["name"]) or "").strip()
        raw_qty = (raw.get(mapping["quantity"]) or "").strip()
        if not raw_name:
            errors.append(
                RowError(row_number=i, message="Missing card name.", raw=sanitize_raw(raw))
            )
            continue

        try:
            qty = int(raw_qty) if raw_qty else 1
        except Exception:
            errors.append(
                RowError(
                    row_number=i,
                    message=f"Invalid quantity '{raw_qty}'.",
                    raw=sanitize_raw(raw),
                )
            )
            continue

        if qty <= 0:
            errors.append(
                RowError(
                    row_number=i, message="Quantity must be > 0.", raw=sanitize_raw(raw)
                )
            )
            continue

        set_code = None
        collector_number = None
        if "set_code" in mapping:
            set_code = normalize_set_code(raw.get(mapping["set_code"]))
        if "collector_number" in mapping:
            collector_number = normalize_collector_number(
                raw.get(mapping["collector_number"])
            )

        rows.append(
            CollectionRow(
                row_number=i,
                name=normalize_card_name(raw_name),
                quantity=qty,
                set_code=set_code,
                collector_number=collector_number,
            )
        )

    return rows, errors


def aggregate_rows(rows: List[CollectionRow]) -> List[CollectionRow]:
    """
    Combine duplicates and sum quantities.

    Keyed by (normalized name, set_code?, collector_number?).
    """
    agg: Dict[Tuple[str, str | None, str | None], CollectionRow] = {}
    for r in rows:
        key = (r.name, r.set_code, r.collector_number)
        if key not in agg:
            agg[key] = CollectionRow(
                row_number=r.row_number,
                name=r.name,
                quantity=r.quantity,
                set_code=r.set_code,
                collector_number=r.collector_number,
            )
        else:
            agg[key].quantity += r.quantity
            # Keep the earliest row number for a stable reference.
            agg[key].row_number = min(agg[key].row_number, r.row_number)

    return list(agg.values())

