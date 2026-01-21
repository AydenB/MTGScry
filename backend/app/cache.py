from __future__ import annotations

import os
import sqlite3
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS scryfall_cache (
  cache_key TEXT PRIMARY KEY,
  fetched_at INTEGER NOT NULL,
  response_json TEXT NOT NULL
);
"""


@dataclass(frozen=True)
class CacheHit:
    cache_key: str
    fetched_at: int
    response_json: str


class SqliteCache:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._lock = threading.Lock()
        self._conn = self._connect()
        self._init_db()

    @staticmethod
    def default_db_path() -> str:
        # backend/ -> mtg-collector/backend/app/cache.py -> backend/
        backend_dir = Path(__file__).resolve().parents[1]
        return str(backend_dir / "scryfall_cache.sqlite")

    def _connect(self) -> sqlite3.Connection:
        # We keep a single connection for performance; guard all access with a lock.
        # FastAPI may run concurrent tasks; sqlite3 connection isn't inherently concurrent-safe.
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute(SCHEMA_SQL)
            self._conn.commit()

    def get(self, cache_key: str) -> Optional[CacheHit]:
        with self._lock:
            row = self._conn.execute(
                "SELECT cache_key, fetched_at, response_json FROM scryfall_cache WHERE cache_key = ?",
                (cache_key,),
            ).fetchone()
            if not row:
                return None
            return CacheHit(
                cache_key=row["cache_key"],
                fetched_at=int(row["fetched_at"]),
                response_json=str(row["response_json"]),
            )

    def get_many(self, cache_keys: List[str]) -> Dict[str, CacheHit]:
        """
        Bulk fetch cache hits for many keys.
        Chunked to avoid SQLite parameter limits.
        """
        if not cache_keys:
            return {}

        # De-duplicate while preserving a stable order for chunking.
        seen: set[str] = set()
        keys: List[str] = []
        for k in cache_keys:
            if k not in seen:
                seen.add(k)
                keys.append(k)

        out: Dict[str, CacheHit] = {}
        # SQLite default max variables is often 999; keep chunk comfortably below.
        chunk_size = 500
        with self._lock:
            for i in range(0, len(keys), chunk_size):
                chunk = keys[i : i + chunk_size]
                placeholders = ",".join(["?"] * len(chunk))
                rows = self._conn.execute(
                    f"""
                    SELECT cache_key, fetched_at, response_json
                    FROM scryfall_cache
                    WHERE cache_key IN ({placeholders})
                    """,
                    tuple(chunk),
                ).fetchall()
                for row in rows:
                    k = str(row["cache_key"])
                    out[k] = CacheHit(
                        cache_key=k,
                        fetched_at=int(row["fetched_at"]),
                        response_json=str(row["response_json"]),
                    )
        return out

    def set(self, cache_key: str, response_json: str) -> None:
        now = int(time.time())
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO scryfall_cache (cache_key, fetched_at, response_json)
                VALUES (?, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET fetched_at=excluded.fetched_at, response_json=excluded.response_json
                """,
                (cache_key, now, response_json),
            )
            self._conn.commit()

    def set_many(self, items: Iterable[tuple[str, str]]) -> None:
        """
        Bulk insert/update many cache entries.
        `items` is an iterable of (cache_key, response_json).
        """
        now = int(time.time())
        rows = [(k, now, v) for (k, v) in items]
        if not rows:
            return
        with self._lock:
            self._conn.executemany(
                """
                INSERT INTO scryfall_cache (cache_key, fetched_at, response_json)
                VALUES (?, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET fetched_at=excluded.fetched_at, response_json=excluded.response_json
                """,
                rows,
            )
            self._conn.commit()

