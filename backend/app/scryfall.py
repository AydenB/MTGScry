from __future__ import annotations

import asyncio
import json
import random
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Tuple

import httpx

from .cache import SqliteCache
from .normalization import normalize_card_name
from .schemas import CardLookup


SCRYFALL_BASE_URL = "https://api.scryfall.com"
SCRYFALL_COLLECTION_MAX = 75


class ScryfallError(RuntimeError):
    def __init__(self, message: str, status_code: int | None = None, details: Any = None):
        super().__init__(message)
        self.status_code = status_code
        self.details = details


@dataclass(frozen=True)
class ScryfallResult:
    lookup: CardLookup
    card_json: Dict[str, Any]
    from_cache: bool


async def _request_json_with_retries(
    client: httpx.AsyncClient,
    method: str,
    url: str,
    *,
    params: Optional[Dict[str, str]] = None,
    json_body: Any | None = None,
    max_attempts: int = 4,
) -> Dict[str, Any]:
    """
    Bounded retry helper for transient failures.
    - Retries: 429, 500, 502, 503, 504, and network errors
    """
    attempt = 0
    while True:
        attempt += 1
        try:
            resp = await client.request(method, url, params=params, json=json_body, timeout=20.0)
        except Exception as e:
            if attempt >= max_attempts:
                raise ScryfallError(f"Network error contacting Scryfall: {e}") from e
            await asyncio.sleep(0.5 * attempt + random.random() * 0.2)
            continue

        if resp.status_code in {429, 500, 502, 503, 504}:
            if attempt >= max_attempts:
                raise ScryfallError(
                    f"Scryfall error after retries (HTTP {resp.status_code}).",
                    status_code=resp.status_code,
                    details=resp.text,
                )
            # Respect Retry-After when present (Scryfall sometimes sets it).
            retry_after = resp.headers.get("Retry-After")
            try:
                delay = float(retry_after) if retry_after else (0.5 * attempt)
            except Exception:
                delay = 0.5 * attempt
            await asyncio.sleep(delay + random.random() * 0.2)
            continue

        # If it's an error, surface Scryfall message when possible.
        if resp.status_code >= 400:
            try:
                payload = resp.json()
                msg = payload.get("details") or payload.get("message") or resp.text
            except Exception:
                msg = resp.text
                payload = None
            raise ScryfallError(
                f"Scryfall request failed (HTTP {resp.status_code}): {msg}",
                status_code=resp.status_code,
                details=payload,
            )

        return resp.json()

def _cache_keys_for_card(card: Dict[str, Any]) -> List[str]:
    """
    Generate useful cache keys for a returned Scryfall card JSON so that
    future lookups (by set+cn or by name) can hit the local cache.
    """
    keys: List[str] = []
    try:
        set_code = str(card.get("set") or "").lower().strip()
        collector_number = str(card.get("collector_number") or "").strip()
        name = normalize_card_name(str(card.get("name") or ""))
    except Exception:
        return keys

    if set_code and collector_number:
        keys.append(f"setcn:{set_code}:{collector_number}")
    if name and set_code:
        keys.append(f"name:{name}|set:{set_code}")
    if name:
        keys.append(f"name:{name}")
    return keys


def _identifier_for_lookup(lookup: CardLookup) -> Dict[str, str]:
    """
    Build a /cards/collection identifier object from our lookup.
    """
    if lookup.set_code and lookup.collector_number:
        return {
            "set": lookup.set_code.lower().strip(),
            "collector_number": lookup.collector_number.strip(),
        }
    ident: Dict[str, str] = {"name": lookup.name}
    if lookup.set_code:
        ident["set"] = lookup.set_code.lower().strip()
    return ident


def _chunked(xs: List[Any], n: int) -> Iterable[List[Any]]:
    for i in range(0, len(xs), n):
        yield xs[i : i + n]


async def prefill_cache_from_collection(
    client: httpx.AsyncClient,
    cache: SqliteCache,
    lookups: List[CardLookup],
    *,
    max_attempts: int = 4,
) -> None:
    """
    Use Scryfall's /cards/collection endpoint to fetch many cards per request
    and populate the local cache. This avoids one-request-per-card behavior.

    Note: /cards/collection expects fairly exact identifiers. Anything still missing
    after this should fall back to the single-card named (exact/fuzzy) logic.
    """
    if not lookups:
        return

    url = f"{SCRYFALL_BASE_URL}/cards/collection"
    for batch in _chunked(lookups, SCRYFALL_COLLECTION_MAX):
        identifiers = [_identifier_for_lookup(l) for l in batch]
        payload = await _request_json_with_retries(
            client,
            "POST",
            url,
            json_body={"identifiers": identifiers},
            max_attempts=max_attempts,
        )
        data = payload.get("data")
        if not isinstance(data, list):
            continue

        to_write: List[tuple[str, str]] = []
        for card in data:
            if not isinstance(card, dict):
                continue
            raw = json.dumps(card)
            for k in _cache_keys_for_card(card):
                to_write.append((k, raw))
        if to_write:
            cache.set_many(to_write)


async def fetch_card(
    client: httpx.AsyncClient,
    cache: SqliteCache,
    lookup: CardLookup,
) -> ScryfallResult:
    """
    Fetch a single card from Scryfall with SQLite caching.

    Lookup strategy:
    - If (set_code, collector_number) present: /cards/{set}/{cn}
    - Else: /cards/named?exact=... (with optional set hint), then fuzzy fallback
    """
    cache_key = lookup.cache_key()
    hit = cache.get(cache_key)
    if hit:
        return ScryfallResult(lookup=lookup, card_json=json.loads(hit.response_json), from_cache=True)

    if lookup.set_code and lookup.collector_number:
        url = f"{SCRYFALL_BASE_URL}/cards/{lookup.set_code}/{lookup.collector_number}"
        card = await _request_json_with_retries(client, "GET", url)
        cache.set(cache_key, json.dumps(card))
        return ScryfallResult(lookup=lookup, card_json=card, from_cache=False)

    # Named lookup
    url = f"{SCRYFALL_BASE_URL}/cards/named"
    set_hint = lookup.set_code.lower().strip() if lookup.set_code else None

    # 1) exact
    try:
        params = {"exact": lookup.name}
        if set_hint:
            params["set"] = set_hint
        card = await _request_json_with_retries(client, "GET", url, params=params)
        cache.set(cache_key, json.dumps(card))
        return ScryfallResult(lookup=lookup, card_json=card, from_cache=False)
    except ScryfallError as e:
        if e.status_code != 404:
            raise

    # 2) fuzzy
    params = {"fuzzy": lookup.name}
    if set_hint:
        params["set"] = set_hint
    card = await _request_json_with_retries(client, "GET", url, params=params)
    cache.set(cache_key, json.dumps(card))
    return ScryfallResult(lookup=lookup, card_json=card, from_cache=False)

