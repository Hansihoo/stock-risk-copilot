from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class MarketIndicator:
    name: str
    value: float
    previous: float
    unit: str
    risk_signal: str
    summary: str
    check_item: str


@dataclass(frozen=True)
class MarketSnapshot:
    as_of: str
    indicators: Tuple[MarketIndicator, ...]
    missing_data: Tuple[str, ...] = ()
