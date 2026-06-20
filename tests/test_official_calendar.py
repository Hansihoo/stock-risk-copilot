from __future__ import annotations

from datetime import date
from pathlib import Path

from stockrisk.collectors.official_calendar import (
    collect_official_calendar,
    parse_official_calendar_payload,
)
from stockrisk.config import ProjectPaths
from tests.conftest import write_sample_project


def test_parse_official_calendar_filters_horizon() -> None:
    events = parse_official_calendar_payload(
        {
            "events": [
                {"date": "2026-06-15", "name": "미국 CPI 발표"},
                {"date": "2026-06-26", "name": "미국 PCE 발표"},
                {"date": "bad-date", "name": "깨진 일정"},
            ]
        },
        today=date(2026, 6, 13),
        horizon_days=7,
    )

    assert [event.name for event in events] == ["미국 CPI 발표"]


def test_collect_official_calendar_from_fixture(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    paths = ProjectPaths.from_root(tmp_path)

    calendar = collect_official_calendar(paths, today=date(2026, 6, 13), use_fixture=True)

    assert {event.name for event in calendar.events} == {"미국 CPI 발표", "FOMC 금리 결정"}


def test_collect_official_calendar_without_live_marks_missing(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    paths = ProjectPaths.from_root(tmp_path)

    calendar = collect_official_calendar(paths, today=date(2026, 6, 13), live=False)

    assert calendar.events == ()
    assert "공식 일정 live 수집 미실행" in calendar.missing_data
