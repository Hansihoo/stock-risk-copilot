from __future__ import annotations

from pathlib import Path

from stockrisk.io.sqlite_cache import SQLiteCache


def test_sqlite_cache_stores_and_reads_text(tmp_path: Path) -> None:
    cache = SQLiteCache(tmp_path / "data" / "cache" / "stockrisk.sqlite3")
    cache.store_text(
        source="fred",
        cache_key="series:DGS10",
        raw_text='{"value": "4.2"}',
        fetched_at="2026-06-13T00:00:00Z",
        data_timestamp="2026-06-12",
    )

    entry = cache.get_text("fred", "series:DGS10")

    assert entry is not None
    assert entry.source == "fred"
    assert entry.cache_key == "series:DGS10"
    assert entry.raw_text == '{"value": "4.2"}'
    assert entry.fallback is False


def test_sqlite_cache_replaces_same_source_and_key(tmp_path: Path) -> None:
    cache = SQLiteCache(tmp_path / "stockrisk.sqlite3")
    cache.store_text(
        source="sec",
        cache_key="submissions:MSFT",
        raw_text="old",
        fetched_at="2026-06-13T00:00:00Z",
    )
    cache.store_text(
        source="sec",
        cache_key="submissions:MSFT",
        raw_text="new",
        fetched_at="2026-06-13T01:00:00Z",
    )

    entries = list(cache.list_entries())

    assert len(entries) == 1
    assert entries[0].raw_text == "new"
    assert entries[0].fetched_at == "2026-06-13T01:00:00Z"
