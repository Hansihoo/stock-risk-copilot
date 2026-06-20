from __future__ import annotations

import importlib.util
import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple

from stockrisk.config import ProjectPaths
from stockrisk.logging_setup import utc_now
from stockrisk.models.prices import BudgetOption, PriceItem, PriceSnapshot

PRICE_SOURCE = "price_snapshot"
DEFAULT_SYMBOLS = ("AMZN", "GOOGL", "NVDA", "VTI", "QQQM", "QQQ", "MSFT", "TSLA")
FX_SYMBOL = "USD/KRW"
PRICE_NAMES = {
    "AMZN": "Amazon",
    "GOOGL": "Alphabet",
    "NVDA": "NVIDIA",
    "VTI": "Vanguard Total Stock Market ETF",
    "QQQM": "Invesco NASDAQ 100 ETF",
    "QQQ": "Invesco QQQ Trust",
    "MSFT": "Microsoft",
    "TSLA": "Tesla",
    FX_SYMBOL: "US Dollar Korean Won",
}


def collect_price_snapshot(
    paths: ProjectPaths,
    symbols: Iterable[str] = DEFAULT_SYMBOLS,
    use_fixture: bool = False,
    live: bool = False,
) -> PriceSnapshot:
    requested = tuple(symbols)
    if use_fixture:
        return _collect_from_fixture(paths.price_snapshot_json, requested)

    if not live:
        return PriceSnapshot(
            as_of=utc_now().isoformat(),
            source=PRICE_SOURCE,
            prices=(),
            missing_data=(
                "가격 live 수집 미실행",
                "live 수집은 명시적으로 요청할 때만 실행",
            ),
        )

    if importlib.util.find_spec("FinanceDataReader") is None:
        return PriceSnapshot(
            as_of=utc_now().isoformat(),
            source=PRICE_SOURCE,
            prices=(),
            missing_data=("FinanceDataReader 패키지 미설치",),
        )

    return _collect_live_prices(requested)


def parse_price_snapshot_payload(
    payload: Mapping[str, Any], symbols: Iterable[str] = DEFAULT_SYMBOLS
) -> Tuple[PriceItem, ...]:
    requested = {symbol.upper() for symbol in symbols}
    prices = []
    for item in payload.get("prices", []):
        if not isinstance(item, Mapping):
            continue
        price = _parse_price_item(item)
        if price is None:
            continue
        if price.symbol.upper() in requested or price.symbol.upper() == FX_SYMBOL:
            prices.append(price)
    return tuple(prices)


def calculate_budget_options(
    snapshot: PriceSnapshot, budget_krw: float = 1_000_000
) -> Tuple[BudgetOption, ...]:
    fx_rate = _usd_krw(snapshot)
    if fx_rate <= 0:
        return ()

    options = []
    for price in snapshot.prices:
        if price.symbol == FX_SYMBOL or price.price <= 0:
            continue
        unit_price_krw = price.price if price.currency.upper() == "KRW" else price.price * fx_rate
        max_whole_shares = int(budget_krw // unit_price_krw)
        options.append(
            BudgetOption(
                symbol=price.symbol,
                name=price.name,
                currency=price.currency,
                unit_price_krw=round(unit_price_krw, 2),
                max_whole_shares=max_whole_shares,
                estimated_cost_krw=round(unit_price_krw * max_whole_shares, 2),
            )
        )
    return tuple(sorted(options, key=lambda item: item.unit_price_krw))


def _collect_from_fixture(path: Path, requested: Tuple[str, ...]) -> PriceSnapshot:
    if not path.exists():
        return PriceSnapshot(
            as_of=utc_now().isoformat(),
            source=PRICE_SOURCE,
            prices=(),
            missing_data=("가격 fixture 없음",),
            fallback=True,
        )
    payload = _load_json(path)
    return PriceSnapshot(
        as_of=str(payload.get("as_of", utc_now().isoformat())),
        source=str(payload.get("source", PRICE_SOURCE)),
        prices=parse_price_snapshot_payload(payload, requested),
        missing_data=tuple(str(item) for item in payload.get("missing", [])),
        fallback=True,
    )


def _collect_live_prices(requested: Tuple[str, ...]) -> PriceSnapshot:
    prices: List[PriceItem] = []
    missing: List[str] = []
    symbols = tuple(dict.fromkeys(requested + (FX_SYMBOL,)))
    for symbol in symbols:
        if symbol == FX_SYMBOL:
            item = _collect_fdr_price(FX_SYMBOL, market="FX", currency="KRW")
        elif symbol.isdigit() and len(symbol) == 6:
            item = _collect_pykrx_price(symbol)
        else:
            item = _collect_fdr_price(symbol, market="US", currency="USD")
        if item is None:
            missing.append("가격 live 수집 실패: %s" % symbol)
            continue
        prices.append(item)

    return PriceSnapshot(
        as_of=utc_now().isoformat(),
        source=PRICE_SOURCE,
        prices=tuple(prices),
        missing_data=tuple(missing),
        fallback=False,
    )


def _collect_fdr_price(symbol: str, market: str, currency: str) -> Optional[PriceItem]:
    try:
        import FinanceDataReader as fdr
    except ImportError:
        return None

    start = (date.today() - timedelta(days=21)).isoformat()
    try:
        frame = fdr.DataReader(symbol, start)
    except Exception:
        return None
    return _price_item_from_frame(symbol, frame, market=market, currency=currency, source="FDR")


def _collect_pykrx_price(symbol: str) -> Optional[PriceItem]:
    try:
        from pykrx import stock
    except ImportError:
        return None

    end = date.today().strftime("%Y%m%d")
    start = (date.today() - timedelta(days=21)).strftime("%Y%m%d")
    try:
        frame = stock.get_market_ohlcv_by_date(start, end, symbol)
    except Exception:
        return None
    if frame.empty:
        return None
    latest = frame.iloc[-1]
    previous = frame.iloc[-2] if len(frame) > 1 else latest
    try:
        price = float(latest["종가"])
        previous_price = float(previous["종가"])
    except (KeyError, TypeError, ValueError):
        return None
    index_value = frame.index[-1]
    return PriceItem(
        symbol=symbol,
        name=PRICE_NAMES.get(symbol, symbol),
        market="KR",
        currency="KRW",
        price=price,
        previous=previous_price,
        as_of=str(index_value.date() if hasattr(index_value, "date") else index_value),
        source="pykrx",
    )


def _price_item_from_frame(
    symbol: str, frame: Any, market: str, currency: str, source: str
) -> Optional[PriceItem]:
    if frame.empty:
        return None
    latest = frame.iloc[-1]
    previous = frame.iloc[-2] if len(frame) > 1 else latest
    try:
        price = float(latest["Close"])
        previous_price = float(previous["Close"])
    except (KeyError, TypeError, ValueError):
        return None
    index_value = frame.index[-1]
    return PriceItem(
        symbol=symbol.upper(),
        name=PRICE_NAMES.get(symbol.upper(), symbol.upper()),
        market=market,
        currency=currency,
        price=price,
        previous=previous_price,
        as_of=str(index_value.date() if hasattr(index_value, "date") else index_value),
        source=source,
    )


def _parse_price_item(item: Mapping[str, Any]) -> Optional[PriceItem]:
    try:
        price = float(item["price"])
        previous = float(item.get("previous", item["price"]))
    except (KeyError, TypeError, ValueError):
        return None
    return PriceItem(
        symbol=str(item.get("symbol", "")).upper(),
        name=str(item.get("name", "")),
        market=str(item.get("market", "")),
        currency=str(item.get("currency", "")),
        price=price,
        previous=previous,
        as_of=str(item.get("as_of", "")),
        source=str(item.get("source", PRICE_SOURCE)),
    )


def _usd_krw(snapshot: PriceSnapshot) -> float:
    for price in snapshot.prices:
        if price.symbol == FX_SYMBOL:
            return price.price
    return 0.0


def _load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        return {}
    return payload
