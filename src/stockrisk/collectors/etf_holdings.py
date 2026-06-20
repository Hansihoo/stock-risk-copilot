from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

from stockrisk.config import ProjectPaths
from stockrisk.logging_setup import utc_now
from stockrisk.models.etf import ETFConstituent, ETFExposureReport, HiddenExposure
from stockrisk.models.portfolio import Portfolio, PortfolioHolding

ETF_SOURCE = "etf_holdings"


def collect_etf_exposure(paths: ProjectPaths, portfolio: Portfolio) -> ETFExposureReport:
    payload = _load_fixture(paths.etf_holdings_json)
    if payload is None:
        return ETFExposureReport(
            as_of=utc_now().isoformat(),
            source=ETF_SOURCE,
            etf_symbols=(),
            exposures=(),
            missing_data=("ETF holdings fixture 없음",),
            fallback=True,
        )

    etf_map = _parse_etf_holdings(payload)
    portfolio_etfs = tuple(
        holding for holding in portfolio.holdings if holding.ticker.upper() in etf_map
    )
    if not portfolio_etfs:
        return ETFExposureReport(
            as_of=str(payload.get("as_of", utc_now().isoformat())),
            source=ETF_SOURCE,
            etf_symbols=(),
            exposures=(),
            missing_data=(),
            fallback=True,
        )

    exposures = _calculate_hidden_exposures(portfolio.holdings, portfolio_etfs, etf_map)
    return ETFExposureReport(
        as_of=str(payload.get("as_of", utc_now().isoformat())),
        source=ETF_SOURCE,
        etf_symbols=tuple(holding.ticker.upper() for holding in portfolio_etfs),
        exposures=exposures,
        missing_data=(),
        fallback=True,
    )


def _calculate_hidden_exposures(
    holdings: Tuple[PortfolioHolding, ...],
    portfolio_etfs: Tuple[PortfolioHolding, ...],
    etf_map: Mapping[str, Tuple[ETFConstituent, ...]],
) -> Tuple[HiddenExposure, ...]:
    direct_weights = {holding.ticker.upper(): holding.weight for holding in holdings}
    rows: Dict[str, HiddenExposure] = {}

    for etf_holding in portfolio_etfs:
        etf_symbol = etf_holding.ticker.upper()
        for constituent in etf_map.get(etf_symbol, ()):
            embedded_weight = round(etf_holding.weight * constituent.weight / 100.0, 4)
            if embedded_weight <= 0:
                continue
            existing = rows.get(constituent.ticker)
            direct_weight = direct_weights.get(constituent.ticker, 0.0)
            if existing:
                rows[constituent.ticker] = HiddenExposure(
                    ticker=existing.ticker,
                    name=existing.name,
                    direct_weight=existing.direct_weight,
                    etf_weight=round(existing.etf_weight + embedded_weight, 4),
                    total_weight=round(
                        existing.direct_weight + existing.etf_weight + embedded_weight, 4
                    ),
                    source_etfs=tuple(dict.fromkeys(existing.source_etfs + (etf_symbol,))),
                    sector=existing.sector,
                    theme=existing.theme,
                )
                continue
            rows[constituent.ticker] = HiddenExposure(
                ticker=constituent.ticker,
                name=constituent.name,
                direct_weight=direct_weight,
                etf_weight=embedded_weight,
                total_weight=round(direct_weight + embedded_weight, 4),
                source_etfs=(etf_symbol,),
                sector=constituent.sector,
                theme=constituent.theme,
            )

    return tuple(sorted(rows.values(), key=lambda row: row.total_weight, reverse=True))


def _parse_etf_holdings(payload: Mapping[str, Any]) -> Dict[str, Tuple[ETFConstituent, ...]]:
    etfs = payload.get("etfs", {})
    if not isinstance(etfs, Mapping):
        return {}
    result: Dict[str, Tuple[ETFConstituent, ...]] = {}
    for etf_symbol, etf_payload in etfs.items():
        if not isinstance(etf_payload, Mapping):
            continue
        holdings = etf_payload.get("holdings", [])
        if not isinstance(holdings, list):
            continue
        etf_name = str(etf_payload.get("name", etf_symbol))
        parsed: List[ETFConstituent] = []
        for item in holdings:
            if isinstance(item, Mapping):
                constituent = _parse_constituent(str(etf_symbol).upper(), etf_name, item)
                parsed.append(constituent)
        result[str(etf_symbol).upper()] = tuple(parsed)
    return result


def _parse_constituent(etf_symbol: str, etf_name: str, item: Mapping[str, Any]) -> ETFConstituent:
    return ETFConstituent(
        etf_symbol=etf_symbol,
        etf_name=etf_name,
        ticker=str(item.get("ticker", "")).upper(),
        name=str(item.get("name", "")),
        sector=str(item.get("sector", "")),
        theme=str(item.get("theme", "")),
        weight=float(item.get("weight", 0.0)),
    )


def _load_fixture(path: Path) -> Optional[Dict[str, Any]]:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        return {}
    return payload
