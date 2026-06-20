from __future__ import annotations

from datetime import date
from pathlib import Path

from stockrisk.config import ProjectPaths
from stockrisk.reports.alerts import render_alert_report
from stockrisk.reports.context_builder import build_daily_context
from stockrisk.reports.dashboard import render_dashboard
from stockrisk.verify.report_checks import FORBIDDEN_PHRASES
from tests.conftest import write_sample_project


def test_dashboard_html_contains_core_visual_sections(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    context = build_daily_context(ProjectPaths.from_root(tmp_path), today=date(2026, 6, 13))

    html = render_dashboard(context)

    assert "Stock Risk Dashboard" in html
    assert "risk-waterfall" in html
    assert "portfolio-treemap" in html
    assert "data-quality-bars" in html
    assert "event-timeline" in html
    assert "hidden-exposure-bars" in html


def test_alert_report_avoids_forbidden_phrases(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    context = build_daily_context(ProjectPaths.from_root(tmp_path), today=date(2026, 6, 13))

    report = render_alert_report(context)

    assert "## 즉시 확인할 알림" in report
    assert "## 데이터 품질 알림" in report
    lowered = report.lower()
    assert all(phrase.lower() not in lowered for phrase in FORBIDDEN_PHRASES)
