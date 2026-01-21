<!--
Tip for GitHub: add screenshots to `docs/` and update the links below.
-->

# MTG Collector Analytics

Import a Magic: The Gathering collection CSV, enrich card data via **Scryfall**, and explore your collection with a clean analytics dashboard (colors, types, sets, rarities, mana curve, and more).

## Features

- **CSV import** with flexible column names (requires *Card Name* + *Quantity*)
- **Deduping + quantity aggregation** keyed by `(name, set_code?, collector_number?)`
- **Fast Scryfall enrichment with persistent caching**
  - uses `POST /cards/collection` batching for misses (up to 75 cards/request)
  - caches raw Scryfall JSON in a local SQLite DB for lightning-fast re-imports
- **Dashboard analytics**
  - color identity + overlaps
  - primary type distribution
  - sets + rarities
  - mana curve bins
  - creature subtype/race/class breakdown
  - format legality distribution (when present)
- **Good error reporting**: row-level errors without aborting the whole import

## Screenshots

- Dashboard: `docs/dashboard.png`
- Import + errors: `docs/import.png`

*(Add these later — the app works fine without them.)*

## Tech stack

- **Frontend**: React + TypeScript + Vite (+ Recharts)
- **Backend**: Python + FastAPI + httpx
- **Caching**: SQLite (local file; ignored by git)

## Project structure

```text
backend/   FastAPI API (CSV upload + Scryfall enrichment + analytics)
frontend/  React UI (upload + dashboard)
examples/  sample CSV
```

## Getting started (local dev)

### Prereqs

- Python 3.11+ (3.13 works)
- Node.js 18+

### Backend (FastAPI)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

API health check:

```bash
curl http://localhost:8000/api/health
```

### Frontend (Vite)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

Vite is configured to proxy `/api` to the backend at `http://localhost:8000`.

## Importing a CSV

### Required columns

- `Card Name`
- `Quantity`

### Optional columns (recommended)

- `Set Code` (e.g. `mh2`, `znr`)
- `Collector Number` (string-safe, e.g. `123`, `123a`, `S-12`)

Example:

```csv
Card Name,Quantity,Set Code,Collector Number
Lightning Bolt,4,m11,146
Sol Ring,1,cmm,391
Fable of the Mirror-Breaker,2,neo,141
Bloodstained Mire,1,ktk,230
```

Tip: providing **set code + collector number** gives the most accurate results.

## API

- `GET /api/health`
- `POST /api/import/csv` (multipart form upload; returns `{ cards, analytics, errors }`)

## Caching details

- The backend stores raw Scryfall JSON in a local SQLite file: `backend/scryfall_cache.sqlite`
- That DB is **intentionally ignored by git** so you don’t commit a giant cache.
- First import of a huge collection is much faster thanks to **batched collection requests**; repeats are usually very fast due to cache hits.

If you ever want to reset the cache:

```bash
rm backend/scryfall_cache.sqlite*
```

## Data source / attribution

This project uses the [Scryfall API](https://scryfall.com/docs/api).

- Please follow Scryfall’s guidelines and terms.
- Consider adding a note in your app/UI like “Card data from Scryfall”.

## Privacy

- Your CSV is processed locally by the backend you run.
- Card enrichment sends **card identifiers** (name and optionally set/collector number) to Scryfall to fetch metadata.
- No accounts, logins, or third-party analytics are included.

## Contributing

PRs welcome. A good workflow:

- Fork the repo
- Create a feature branch
- Keep changes focused and documented
- Open a PR with a short summary + test plan

## License

To open-source this on GitHub, add a `LICENSE` file (common choices: MIT, Apache-2.0, GPL-3.0) and update this section.

Suggested default: **MIT**.

## Disclaimer

Magic: The Gathering is © Wizards of the Coast. This project is unofficial fan software and is not affiliated with Wizards of the Coast.

