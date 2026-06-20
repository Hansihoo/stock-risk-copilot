from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class PriceItem:
    symbol: str
    name: str
    market: str
    currency: str
    price: float
    previous: float
    as_of: str
    source: str


@dataclass(frozen=True)
class PriceSnapshot:
    as_of: str
    source: str
    prices: Tuple[PriceItem, ...]
    missing_data: Tuple[str, ...] = ()
    fallback: bool = False


@dataclass(frozen=True)
class BudgetOption:
    symbol: str
    name: str
    currency: str
    unit_price_krw: float
    max_whole_shares: int
    estimated_cost_krw: float
