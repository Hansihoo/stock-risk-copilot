from __future__ import annotations

from datetime import date
from pathlib import Path

from stockrisk.config import ProjectPaths
from stockrisk.reports.context_builder import build_daily_context, context_to_dict
from tests.conftest import write_sample_project


def test_beginner_alerts_are_limited_and_ranked(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    context = build_daily_context(ProjectPaths.from_root(tmp_path), today=date(2026, 6, 13))

    assert 1 <= len(context.alerts) <= 3
    assert context.alerts[0].level in {"관찰", "주의", "경계"}
    assert any(alert.level == "경계" for alert in context.alerts)


def test_context_to_dict_includes_beginner_alerts(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    context = build_daily_context(ProjectPaths.from_root(tmp_path), today=date(2026, 6, 13))

    payload = context_to_dict(context)

    assert "alerts" in payload
    assert payload["alerts"][0]["title"]
    assert payload["alerts"][0]["check_items"]
