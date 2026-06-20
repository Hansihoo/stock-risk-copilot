from __future__ import annotations

from pathlib import Path

from stockrisk.config import ProjectPaths


def test_private_portfolio_takes_priority(tmp_path: Path) -> None:
    paths = ProjectPaths.from_root(tmp_path)
    paths.ensure_runtime_dirs()
    sample = paths.data_dir / "portfolio.csv"
    private = paths.data_dir / "private" / "portfolio.csv"
    sample.write_text("sample", encoding="utf-8")
    private.write_text("private", encoding="utf-8")

    assert paths.portfolio_csv == private


def test_cache_db_path_is_inside_data_cache(tmp_path: Path) -> None:
    paths = ProjectPaths.from_root(tmp_path)
    paths.ensure_runtime_dirs()

    assert paths.cache_db == tmp_path.resolve() / "data" / "cache" / "stockrisk.sqlite3"
    assert paths.cache_db.parent.exists()
