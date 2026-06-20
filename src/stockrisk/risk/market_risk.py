from __future__ import annotations

from typing import List

from stockrisk.models.market import MarketSnapshot
from stockrisk.models.risk import RiskAssessment, RiskFactor, clamp_score, severity_from_score


def calculate_market_risk(snapshot: MarketSnapshot) -> RiskAssessment:
    factors: List[RiskFactor] = []
    for indicator in snapshot.indicators:
        score = _signal_score(indicator.risk_signal)
        if score <= 0:
            continue
        direction = _direction_text(indicator.value, indicator.previous)
        factors.append(
            RiskFactor(
                source="market",
                title="%s 위험 신호" % indicator.name,
                detail="%s 값이 %s에서 %s%s로 %s. %s"
                % (
                    indicator.name,
                    _format_number(indicator.previous),
                    _format_number(indicator.value),
                    indicator.unit,
                    direction,
                    indicator.summary,
                ),
                score=score,
                severity=severity_from_score(score),
                tags=(indicator.name,),
                check_items=(indicator.check_item,),
            )
        )
    return RiskAssessment(
        source="market",
        score=clamp_score(sum(factor.score for factor in factors)),
        factors=tuple(factors),
        missing_data=snapshot.missing_data,
    )


def _signal_score(signal: str) -> float:
    normalized = signal.lower()
    if normalized == "high":
        return 22
    if normalized == "elevated":
        return 13
    return 0


def _direction_text(value: float, previous: float) -> str:
    if value > previous:
        return "올랐습니다"
    if value < previous:
        return "내렸습니다"
    return "비슷합니다"


def _format_number(value: float) -> str:
    if abs(value) >= 100:
        return "%.0f" % value
    return "%.2f" % value
