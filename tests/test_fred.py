from __future__ import annotations

from pathlib import Path

from stockrisk.collectors.fred import (
    collect_fred_snapshot,
    fred_snapshot_to_market_snapshot,
    parse_fred_series,
)
from stockrisk.config import ProjectPaths
from stockrisk.risk.market_risk import calculate_market_risk
from tests.conftest import write_sample_project


def test_parse_fred_series_ignores_missing_values() -> None:
    series = parse_fred_series(
        "DGS10",
        {
            "observations": [
                {"date": "2026-06-12", "value": "4.45"},
                {"date": "2026-06-11", "value": "."},
                {"date": "2026-06-10", "value": "4.18"},
            ]
        },
    )

    assert len(series.observations) == 2
    assert series.observations[0].value == 4.45
    assert series.observations[1].date == "2026-06-10"


def test_collect_fred_snapshot_from_fixture(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    paths = ProjectPaths.from_root(tmp_path)

    snapshot = collect_fred_snapshot(paths, use_fixture=True)

    assert snapshot.fallback is True
    assert {series.series_id for series in snapshot.series} == {
        "DGS10",
        "FEDFUNDS",
        "CPIAUCSL",
        "UNRATE",
    }


def test_collect_fred_without_live_marks_missing(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    paths = ProjectPaths.from_root(tmp_path)

    snapshot = collect_fred_snapshot(paths, env={}, use_fixture=False, live=False)

    assert snapshot.series == ()
    assert "FRED live 수집 미실행" in snapshot.missing_data


def test_fred_snapshot_converts_to_market_risk(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    paths = ProjectPaths.from_root(tmp_path)
    snapshot = collect_fred_snapshot(paths, use_fixture=True)

    market_snapshot = fred_snapshot_to_market_snapshot(snapshot)
    assessment = calculate_market_risk(market_snapshot)

    assert any(indicator.name == "미국 10년물 금리" for indicator in market_snapshot.indicators)
    assert assessment.score > 0
