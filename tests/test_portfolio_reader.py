from __future__ import annotations

from pathlib import Path

import pytest

from stockrisk.io.portfolio_reader import PortfolioValidationError, read_portfolio
from tests.conftest import write_sample_project


def test_read_portfolio_success(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    portfolio = read_portfolio(tmp_path / "data" / "portfolio.csv")
    assert len(portfolio.holdings) == 5
    assert round(portfolio.total_weight(), 1) == 100
    assert portfolio.weight_by_sector()["반도체"] == 70


def test_read_itemized_portfolio_calculates_weights(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "portfolio.csv").write_text(
        "\n".join(
            [
                (
                    "ticker,name,market,sector,theme,currency,quantity,average_price,"
                    "current_price,fx_rate_krw,price_source,liquidity"
                ),
                "MSFT,Microsoft,US,기술주,빅테크,USD,2,100,120,1500,user_snapshot,public",
                (
                    "PRIVATE1,Private Sample Asset,PRIVATE,대체자산,수동입력,USD,1,"
                    "208,178.88,1500,manual,private"
                ),
                "005610,SPC삼립,KR,소비재,국내개별주,KRW,10,49700,41150,1,user_snapshot,public",
            ]
        ),
        encoding="utf-8",
    )

    portfolio = read_portfolio(data_dir / "portfolio.csv")
    by_ticker = {holding.ticker: holding for holding in portfolio.holdings}

    assert round(portfolio.total_weight(), 1) == 100
    assert by_ticker["MSFT"].current_value == 360000
    assert by_ticker["PRIVATE1"].current_value == 268320
    assert by_ticker["PRIVATE1"].unrealized_return_pct == -14
    assert by_ticker["PRIVATE1"].liquidity == "private"


def test_missing_required_column_fails(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "portfolio.csv").write_text(
        "ticker,name,weight\nNVDA,NVIDIA,100\n", encoding="utf-8"
    )
    with pytest.raises(PortfolioValidationError, match="필수 컬럼"):
        read_portfolio(data_dir / "portfolio.csv")


def test_duplicate_ticker_fails(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "portfolio.csv").write_text(
        "\n".join(
            [
                "ticker,name,market,sector,theme,weight,currency",
                "NVDA,NVIDIA,US,반도체,반도체/AI,50,USD",
                "NVDA,NVIDIA,US,반도체,반도체/AI,50,USD",
            ]
        ),
        encoding="utf-8",
    )
    with pytest.raises(PortfolioValidationError, match="중복 티커"):
        read_portfolio(data_dir / "portfolio.csv")


def test_weight_over_100_fails(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "portfolio.csv").write_text(
        "\n".join(
            [
                "ticker,name,market,sector,theme,weight,currency",
                "NVDA,NVIDIA,US,반도체,반도체/AI,80,USD",
                "AAPL,Apple,US,기술주,빅테크,30,USD",
            ]
        ),
        encoding="utf-8",
    )
    with pytest.raises(PortfolioValidationError, match="100%"):
        read_portfolio(data_dir / "portfolio.csv")
