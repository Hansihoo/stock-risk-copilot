from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class ETFConstituent:
    etf_symbol: str
    etf_name: str
    ticker: str
    name: str
    sector: str
    theme: str
    weight: float


@dataclass(frozen=True)
class HiddenExposure:
    ticker: str
    name: str
    direct_weight: float
    etf_weight: float
    total_weight: float
    source_etfs: Tuple[str, ...]
    sector: str
    theme: str


@dataclass(frozen=True)
class ETFExposureReport:
    as_of: str
    source: str
    etf_symbols: Tuple[str, ...]
    exposures: Tuple[HiddenExposure, ...]
    missing_data: Tuple[str, ...] = ()
    fallback: bool = False
