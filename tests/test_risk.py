from __future__ import annotations

from datetime import date
from pathlib import Path

from stockrisk.io.json_store import load_event_calendar, load_market_snapshot
from stockrisk.io.portfolio_reader import read_portfolio
from stockrisk.risk.event_risk import calculate_event_risk
from stockrisk.risk.market_risk import calculate_market_risk
from stockrisk.risk.portfolio_risk import calculate_portfolio_risk
from stockrisk.risk.risk_score import aggregate_risk
from tests.conftest import write_sample_project


def test_portfolio_concentration_detects_theme_risk(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    portfolio = read_portfolio(tmp_path / "data" / "portfolio.csv")
    assessment = calculate_portfolio_risk(portfolio)
    assert assessment.score > 0
    assert any("반도체/AI" in factor.title for factor in assessment.factors)
    assert "NVDA" in {ticker for factor in assessment.factors for ticker in factor.affected_tickers}


def test_event_risk_matches_portfolio(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    portfolio = read_portfolio(tmp_path / "data" / "portfolio.csv")
    calendar = load_event_calendar(tmp_path / "data" / "fixtures" / "events_week.json")
    assessment = calculate_event_risk(calendar, portfolio, date(2026, 6, 13))
    assert assessment.score >= 18
    assert "005930" in assessment.factors[0].affected_tickers


def test_market_risk_from_snapshot(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    snapshot = load_market_snapshot(tmp_path / "data" / "fixtures" / "market_snapshot.json")
    assessment = calculate_market_risk(snapshot)
    assert assessment.score == 13
    assert assessment.missing_data == ("뉴스 감성 데이터",)


def test_aggregate_risk_has_grade_and_missing_data(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    portfolio = read_portfolio(tmp_path / "data" / "portfolio.csv")
    portfolio_risk = calculate_portfolio_risk(portfolio)
    market_risk = calculate_market_risk(
        load_market_snapshot(tmp_path / "data" / "fixtures" / "market_snapshot.json")
    )
    event_risk = calculate_event_risk(
        load_event_calendar(tmp_path / "data" / "fixtures" / "events_week.json"),
        portfolio,
        date(2026, 6, 13),
    )
    breakdown = aggregate_risk([portfolio_risk, market_risk, event_risk], portfolio)
    assert 0 <= breakdown.total_score <= 100
    assert breakdown.grade in {"낮음", "중간", "높음", "매우 높음"}
    assert "뉴스 감성 데이터" in breakdown.missing_data
