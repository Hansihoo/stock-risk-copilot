from __future__ import annotations

from pathlib import Path

from stockrisk.collectors import prices as price_collector
from stockrisk.collectors.prices import (
    calculate_budget_options,
    collect_price_snapshot,
)
from stockrisk.config import ProjectPaths
from stockrisk.models.prices import PriceItem, PriceSnapshot
from tests.conftest import write_sample_project


def test_collect_price_snapshot_from_fixture(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    paths = ProjectPaths.from_root(tmp_path)

    snapshot = collect_price_snapshot(paths, use_fixture=True)

    assert snapshot.fallback is True
    assert {price.symbol for price in snapshot.prices} == {
        "USD/KRW",
        "AMZN",
        "NVDA",
        "QQQ",
        "MSFT",
    }


def test_collect_price_snapshot_without_live_marks_missing(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    paths = ProjectPaths.from_root(tmp_path)

    snapshot = collect_price_snapshot(paths, use_fixture=False, live=False)

    assert snapshot.prices == ()
    assert any("live" in item for item in snapshot.missing_data)


def test_budget_options_use_whole_share_budget(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    paths = ProjectPaths.from_root(tmp_path)
    snapshot = collect_price_snapshot(paths, use_fixture=True)

    options = calculate_budget_options(snapshot, budget_krw=1_000_000)
    by_symbol = {option.symbol: option for option in options}

    assert by_symbol["NVDA"].max_whole_shares == 3
    assert by_symbol["AMZN"].max_whole_shares == 2
    assert by_symbol["QQQ"].max_whole_shares == 0
    assert by_symbol["NVDA"].estimated_cost_krw == 939_105.0


def test_budget_options_require_fx_rate() -> None:
    snapshot = PriceSnapshot(
        as_of="2026-06-13T09:00:00+09:00",
        source="test",
        prices=(
            PriceItem(
                symbol="AMZN",
                name="Amazon",
                market="US",
                currency="USD",
                price=238.55,
                previous=212.44,
                as_of="2026-06-13T09:00:00+09:00",
                source="test",
            ),
        ),
    )

    assert calculate_budget_options(snapshot, budget_krw=1_000_000) == ()


def test_live_price_snapshot_uses_collected_prices(monkeypatch, tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    paths = ProjectPaths.from_root(tmp_path)

    monkeypatch.setattr(
        price_collector.importlib.util,
        "find_spec",
        lambda name: object() if name == "FinanceDataReader" else None,
    )

    def fake_fdr_price(symbol: str, market: str, currency: str) -> PriceItem:
        return PriceItem(
            symbol=symbol,
            name=symbol,
            market=market,
            currency=currency,
            price=100.0 if symbol != "USD/KRW" else 1500.0,
            previous=90.0 if symbol != "USD/KRW" else 1490.0,
            as_of="2026-06-13",
            source="test",
        )

    monkeypatch.setattr(price_collector, "_collect_fdr_price", fake_fdr_price)

    snapshot = collect_price_snapshot(paths, symbols=("AMZN",), live=True)

    assert snapshot.fallback is False
    assert {price.symbol for price in snapshot.prices} == {"AMZN", "USD/KRW"}
    options = calculate_budget_options(snapshot, budget_krw=1_000_000)
    assert options[0].max_whole_shares == 6
