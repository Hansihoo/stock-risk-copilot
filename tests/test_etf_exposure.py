from __future__ import annotations

from pathlib import Path

from stockrisk.collectors.etf_holdings import collect_etf_exposure
from stockrisk.config import ProjectPaths
from stockrisk.io.portfolio_reader import read_portfolio
from stockrisk.risk.etf_exposure import calculate_etf_exposure_risk
from tests.conftest import write_sample_project


def test_etf_hidden_exposure_detects_direct_overlap(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    portfolio_csv = tmp_path / "data" / "portfolio.csv"
    portfolio_csv.write_text(
        "\n".join(
            [
                "ticker,name,market,sector,theme,weight,currency",
                "NVDA,NVIDIA,US,반도체,반도체/AI,20,USD",
                "QQQ,Invesco QQQ Trust,US,ETF,나스닥100,30,USD",
                "MSFT,Microsoft,US,기술주,빅테크,20,USD",
                "005930,삼성전자,KR,반도체,반도체/AI,30,KRW",
            ]
        ),
        encoding="utf-8",
    )
    portfolio = read_portfolio(portfolio_csv)

    report = collect_etf_exposure(ProjectPaths.from_root(tmp_path), portfolio)
    by_ticker = {exposure.ticker: exposure for exposure in report.exposures}

    assert report.etf_symbols == ("QQQ",)
    assert by_ticker["NVDA"].direct_weight == 20
    assert by_ticker["NVDA"].etf_weight == 2.64
    assert by_ticker["NVDA"].total_weight == 22.64

    assessment = calculate_etf_exposure_risk(report)
    assert assessment.score > 0
    assert any("NVIDIA" in factor.title for factor in assessment.factors)


def test_etf_hidden_exposure_is_empty_without_portfolio_etfs(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    portfolio = read_portfolio(tmp_path / "data" / "portfolio.csv")

    report = collect_etf_exposure(ProjectPaths.from_root(tmp_path), portfolio)

    assert report.etf_symbols == ()
    assert report.exposures == ()
    assert calculate_etf_exposure_risk(report).score == 0
