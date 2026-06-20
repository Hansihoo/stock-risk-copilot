from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Tuple


@dataclass(frozen=True)
class PortfolioHolding:
    ticker: str
    name: str
    market: str
    sector: str
    theme: str
    weight: float
    currency: str
    quantity: float = 0.0
    average_price: float = 0.0
    current_price: float = 0.0
    cost_basis: float = 0.0
    current_value: float = 0.0
    valuation_currency: str = ""
    unrealized_return_pct: float = 0.0
    price_source: str = ""
    liquidity: str = ""


@dataclass(frozen=True)
class Portfolio:
    holdings: Tuple[PortfolioHolding, ...]
    warnings: Tuple[str, ...] = ()

    def total_weight(self) -> float:
        return round(sum(holding.weight for holding in self.holdings), 4)

    def weight_by_sector(self) -> Dict[str, float]:
        return self._weight_by("sector")

    def weight_by_theme(self) -> Dict[str, float]:
        return self._weight_by("theme")

    def top_holdings(self, limit: int = 5) -> List[PortfolioHolding]:
        return sorted(self.holdings, key=lambda item: item.weight, reverse=True)[:limit]

    def matching_holdings(
        self, sectors: Iterable[str], themes: Iterable[str]
    ) -> Tuple[PortfolioHolding, ...]:
        sector_set = {item.lower() for item in sectors}
        theme_set = {item.lower() for item in themes}
        matches = [
            holding
            for holding in self.holdings
            if holding.sector.lower() in sector_set or holding.theme.lower() in theme_set
        ]
        return tuple(matches)

    def _weight_by(self, attr_name: str) -> Dict[str, float]:
        totals: Dict[str, float] = {}
        for holding in self.holdings:
            key = getattr(holding, attr_name)
            totals[key] = round(totals.get(key, 0.0) + holding.weight, 4)
        return dict(sorted(totals.items(), key=lambda item: item[1], reverse=True))
