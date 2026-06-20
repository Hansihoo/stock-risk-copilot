from __future__ import annotations

from typing import Dict, Iterable, List, Set, Tuple

from stockrisk.models.portfolio import Portfolio
from stockrisk.models.risk import (
    RiskAssessment,
    RiskBreakdown,
    RiskFactor,
    clamp_score,
    grade_from_score,
)

SOURCE_WEIGHTS = {
    "portfolio": 0.4,
    "market": 0.3,
    "events": 0.2,
    "filings": 0.05,
    "etf_overlap": 0.08,
    "news": 0.05,
}


def aggregate_risk(assessments: Iterable[RiskAssessment], portfolio: Portfolio) -> RiskBreakdown:
    contribution_map: Dict[str, float] = {}
    factors: List[RiskFactor] = []
    missing_data: List[str] = []

    for assessment in assessments:
        weight = SOURCE_WEIGHTS.get(assessment.source, 0.0)
        contribution = clamp_score(assessment.score * weight)
        contribution_map[assessment.source] = contribution
        factors.extend(assessment.factors)
        missing_data.extend(assessment.missing_data)

    for source in SOURCE_WEIGHTS:
        contribution_map.setdefault(source, 0.0)

    total_score = clamp_score(sum(contribution_map.values()))
    sorted_factors = tuple(sorted(factors, key=lambda item: item.score, reverse=True))
    affected = _affected_tickers(sorted_factors, portfolio)
    return RiskBreakdown(
        total_score=total_score,
        grade=grade_from_score(total_score),
        contributions=contribution_map,
        factors=sorted_factors,
        affected_tickers=affected,
        missing_data=tuple(dict.fromkeys(missing_data)),
    )


def _affected_tickers(factors: Iterable[RiskFactor], portfolio: Portfolio) -> Tuple[str, ...]:
    tickers: List[str] = []
    seen: Set[str] = set()
    for factor in factors:
        for ticker in factor.affected_tickers:
            if ticker not in seen:
                seen.add(ticker)
                tickers.append(ticker)
    if tickers:
        return tuple(tickers)
    return tuple(holding.ticker for holding in portfolio.top_holdings(5))
