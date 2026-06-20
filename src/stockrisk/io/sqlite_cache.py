from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional


@dataclass(frozen=True)
class CacheEntry:
    source: str
    cache_key: str
    fetched_at: str
    data_timestamp: str
    status: str
    fallback: bool
    missing_reason: str
    content_type: str
    raw_text: str


class SQLiteCache:
    def __init__(self, path: Path) -> None:
        self.path = path

    def initialize(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS raw_responses (
                    source TEXT NOT NULL,
                    cache_key TEXT NOT NULL,
                    fetched_at TEXT NOT NULL,
                    data_timestamp TEXT NOT NULL,
                    status TEXT NOT NULL,
                    fallback INTEGER NOT NULL,
                    missing_reason TEXT NOT NULL,
                    content_type TEXT NOT NULL,
                    raw_text TEXT NOT NULL,
                    PRIMARY KEY (source, cache_key)
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_raw_responses_fetched_at
                ON raw_responses (fetched_at)
                """
            )

    def store_text(
        self,
        source: str,
        cache_key: str,
        raw_text: str,
        fetched_at: str,
        status: str = "ok",
        data_timestamp: str = "",
        fallback: bool = False,
        missing_reason: str = "",
        content_type: str = "application/json",
    ) -> None:
        self.initialize()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO raw_responses (
                    source,
                    cache_key,
                    fetched_at,
                    data_timestamp,
                    status,
                    fallback,
                    missing_reason,
                    content_type,
                    raw_text
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    source,
                    cache_key,
                    fetched_at,
                    data_timestamp,
                    status,
                    int(fallback),
                    missing_reason,
                    content_type,
                    raw_text,
                ),
            )

    def get_text(self, source: str, cache_key: str) -> Optional[CacheEntry]:
        self.initialize()
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT source, cache_key, fetched_at, data_timestamp, status, fallback,
                       missing_reason, content_type, raw_text
                FROM raw_responses
                WHERE source = ? AND cache_key = ?
                """,
                (source, cache_key),
            ).fetchone()
        if row is None:
            return None
        return _entry_from_row(row)

    def list_entries(self, limit: int = 20) -> Iterable[CacheEntry]:
        self.initialize()
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT source, cache_key, fetched_at, data_timestamp, status, fallback,
                       missing_reason, content_type, raw_text
                FROM raw_responses
                ORDER BY fetched_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return tuple(_entry_from_row(row) for row in rows)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.path))
        conn.execute("PRAGMA journal_mode=WAL")
        return conn


def _entry_from_row(row: sqlite3.Row) -> CacheEntry:
    return CacheEntry(
        source=str(row[0]),
        cache_key=str(row[1]),
        fetched_at=str(row[2]),
        data_timestamp=str(row[3]),
        status=str(row[4]),
        fallback=bool(row[5]),
        missing_reason=str(row[6]),
        content_type=str(row[7]),
        raw_text=str(row[8]),
    )
