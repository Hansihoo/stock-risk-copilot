from __future__ import annotations

from datetime import date
from pathlib import Path

from stockrisk.collectors import sec_edgar
from stockrisk.collectors.sec_edgar import (
    collect_sec_filings,
    load_ticker_cik,
    normalize_cik,
)
from stockrisk.config import ProjectPaths
from stockrisk.io.portfolio_reader import read_portfolio
from stockrisk.risk.filing_risk import calculate_filing_risk
from tests.conftest import write_sample_project


def test_normalize_cik_zero_pads_digits() -> None:
    assert normalize_cik("789019") == "0000789019"
    assert normalize_cik("CIK0001045810") == "0001045810"
    assert normalize_cik("") == ""


def test_collect_sec_filings_from_fixture(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    paths = ProjectPaths.from_root(tmp_path)
    portfolio = read_portfolio(paths.portfolio_csv)

    snapshot = collect_sec_filings(paths, portfolio, use_fixture=True)

    assert snapshot.fallback is True
    assert {filing.ticker for filing in snapshot.filings} == {"NVDA", "AAPL", "MSFT"}
    assert any(filing.form_type == "8-K" for filing in snapshot.filings)


def test_collect_sec_filings_without_live_marks_missing(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    paths = ProjectPaths.from_root(tmp_path)
    portfolio = read_portfolio(paths.portfolio_csv)

    snapshot = collect_sec_filings(paths, portfolio, env={}, use_fixture=False, live=False)

    assert snapshot.filings == ()
    assert "SEC EDGAR live 수집 미실행" in snapshot.missing_data


def test_load_ticker_cik_returns_empty_when_missing(tmp_path: Path) -> None:
    assert load_ticker_cik(tmp_path / "missing.csv") == {}


def test_filing_risk_scores_recent_material_filings(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    paths = ProjectPaths.from_root(tmp_path)
    portfolio = read_portfolio(paths.portfolio_csv)
    snapshot = collect_sec_filings(paths, portfolio, use_fixture=True)

    assessment = calculate_filing_risk(snapshot, today=date(2026, 6, 13))

    assert assessment.score > 0
    assert any("NVIDIA" in factor.title for factor in assessment.factors)
    assert "NVDA" in {ticker for factor in assessment.factors for ticker in factor.affected_tickers}


def test_sec_live_falls_back_to_fixture_when_blocked(monkeypatch, tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    paths = ProjectPaths.from_root(tmp_path)
    portfolio = read_portfolio(paths.portfolio_csv)

    monkeypatch.setattr(
        sec_edgar,
        "_cached_or_fetch",
        lambda cache, cache_key, cik, user_agent: sec_edgar._FetchResult(
            None, "HTTP 403 Forbidden"
        ),
    )

    snapshot = collect_sec_filings(
        paths,
        portfolio,
        env={"STOCKRISK_SEC_USER_AGENT": "StockRiskCopilot contact@example.com"},
        live=True,
    )

    assert snapshot.fallback is True
    assert {filing.ticker for filing in snapshot.filings} == {"NVDA", "AAPL", "MSFT"}
    assert any("HTTP 403 Forbidden" in item for item in snapshot.missing_data)
