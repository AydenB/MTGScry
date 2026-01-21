from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager
from typing import List

import httpx
from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .analytics import compute_analytics
from .cache import SqliteCache
from .csv_import import aggregate_rows, parse_collection_csv
from .flatten import flatten_scryfall_card
from .normalization import normalize_card_name
from .schemas import CardLookup, HealthResponse, ImportResponse, RowError
from .scryfall import ScryfallError, fetch_card, prefill_cache_from_collection


cache = SqliteCache(SqliteCache.default_db_path())


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient(
        headers={
            "Accept": "application/json",
            "User-Agent": "mtg-collector-analytics (local)",
        }
    ) as client:
        app.state.http = client
        yield


app = FastAPI(title="MTG Collector Analytics", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok")


@app.post("/api/import/csv", response_model=ImportResponse)
async def import_csv(file: UploadFile = File(...)) -> ImportResponse:
    csv_bytes = await file.read()
    rows, parse_errors = parse_collection_csv(csv_bytes)
    aggregated = aggregate_rows(rows)

    errors: List[RowError] = list(parse_errors)

    # Build lookups for unique aggregated rows.
    lookups: List[CardLookup] = []
    for r in aggregated:
        lookups.append(
            CardLookup(
                name=r.name,
                normalized_name=normalize_card_name(r.name),
                set_code=r.set_code,
                collector_number=r.collector_number,
            )
        )

    # 1) Fast path: bulk read cache once (avoids per-row sqlite connection overhead).
    cache_keys = [l.cache_key() for l in lookups]
    hits = cache.get_many(cache_keys)

    # 2) For misses, try Scryfall /cards/collection in batches (75 per request),
    # then re-check cache. Any remaining misses fall back to the existing
    # exact->fuzzy per-card logic.
    missing_lookups = [l for l in lookups if l.cache_key() not in hits]
    if missing_lookups:
        await prefill_cache_from_collection(app.state.http, cache, missing_lookups)
        hits = cache.get_many(cache_keys)

    cards_out = []
    still_missing_rows = []
    for r, l in zip(aggregated, lookups):
        hit = hits.get(l.cache_key())
        if hit:
            try:
                card_json = json.loads(hit.response_json)
                cards_out.append(flatten_scryfall_card(card_json, quantity=r.quantity))
                continue
            except Exception:
                # Fall through to network lookup below if cached payload is corrupt.
                pass
        still_missing_rows.append((r, l))

    if still_missing_rows:
        sem = asyncio.Semaphore(8)  # small concurrency to be polite to Scryfall

        async def enrich_one(r, lookup):
            async with sem:
                try:
                    result = await fetch_card(app.state.http, cache, lookup)
                    return flatten_scryfall_card(result.card_json, quantity=r.quantity)
                except ScryfallError as e:
                    errors.append(
                        RowError(
                            row_number=r.row_number,
                            message=str(e),
                            raw={
                                "name": r.name,
                                "quantity": r.quantity,
                                "set_code": r.set_code,
                                "collector_number": r.collector_number,
                            },
                        )
                    )
                    return None

        enriched = await asyncio.gather(
            *(enrich_one(r, l) for (r, l) in still_missing_rows)
        )
        cards_out.extend([c for c in enriched if c is not None])

    cards_out.sort(key=lambda c: (c.name.lower(), c.set_code, c.collector_number))

    analytics = compute_analytics(cards_out)
    return ImportResponse(cards=cards_out, analytics=analytics, errors=errors)

