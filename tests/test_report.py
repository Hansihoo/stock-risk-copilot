from __future__ import annotations

from datetime import date
from pathlib import Path

from stockrisk.config import ProjectPaths
from stockrisk.reports.context_builder import build_daily_context, context_to_dict
from stockrisk.reports.daily_report import render_daily_report
from stockrisk.verify.report_checks import validate_report_text
from tests.conftest import write_sample_project


def test_daily_report_contains_required_sections(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    context = build_daily_context(ProjectPaths.from_root(tmp_path), today=date(2026, 6, 13))
    report = render_daily_report(context)
    assert "## 오늘 포트폴리오 위험도" in report
    assert "## 데이터 신뢰도" in report
    assert "## 초보자 경보" in report
    assert "## ETF 숨은 노출" in report
    assert "## 가격과 지정 예산 기준 가능 수량" in report
    assert "지정 예산 기준 가능 수량" in report
    assert "## 초보자용 설명" in report
    assert "## 수집 실패 알림" in report
    assert "## 근거 데이터" in report
    assert "미국 공시" in report
    assert "가격/환율" in report
    assert validate_report_text(report) == []


def test_context_to_dict_is_codex_friendly(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    context = build_daily_context(ProjectPaths.from_root(tmp_path), today=date(2026, 6, 13))
    payload = context_to_dict(context)
    assert payload["risk"]["grade"] in {"낮음", "중간", "높음", "매우 높음"}
    assert payload["portfolio"][0]["ticker"] == "005930"
    assert payload["top_factors"]
    assert "filings" in payload
    assert "etf_exposure" in payload
    assert "prices" in payload
    assert "budget_options" in payload
    assert "alerts" in payload
    assert "data_quality" in payload
    assert "visuals" in payload
    assert "collection_failures" in payload
    assert "evidence" in payload
    assert payload["data_quality"]["score"] >= 0
    assert payload["visuals"]["risk_waterfall"]
    assert payload["visuals"]["portfolio_exposure"]
    assert payload["visuals"]["data_quality_bars"]
    assert "hidden_exposure" in payload["visuals"]
    assert any(item["source"] == "prices" for item in payload["evidence"])
    assert any(item["status"] != "ok" for item in payload["collection_failures"])
    assert any(option["symbol"] == "NVDA" for option in payload["budget_options"])
