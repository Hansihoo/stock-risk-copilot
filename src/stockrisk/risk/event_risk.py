from __future__ import annotations

from datetime import date
from typing import List

from stockrisk.models.events import EventCalendar, EventItem
from stockrisk.models.portfolio import Portfolio
from stockrisk.models.risk import RiskAssessment, RiskFactor, clamp_score, severity_from_score


def calculate_event_risk(
    calendar: EventCalendar, portfolio: Portfolio, today: date
) -> RiskAssessment:
    factors: List[RiskFactor] = []
    for event in calendar.events:
        days_until = (event.date - today).days
        if days_until < 0 or days_until > 7:
            continue
        score = _event_score(event, days_until)
        if score <= 0:
            continue
        affected = portfolio.matching_holdings(event.affected_sectors, event.affected_themes)
        affected_tickers = tuple(holding.ticker for holding in affected)
        when = "오늘" if days_until == 0 else "%s일 뒤" % days_until
        factors.append(
            RiskFactor(
                source="events",
                title="%s 예정" % event.name,
                detail="%s %s 일정이 있습니다. %s" % (when, event.name, event.summary),
                score=score,
                severity=severity_from_score(score),
                tags=event.affected_sectors + event.affected_themes,
                affected_tickers=affected_tickers,
                check_items=event.check_items,
            )
        )

    score = clamp_score(sum(factor.score for factor in factors))
    return RiskAssessment(
        source="events",
        score=score,
        factors=tuple(factors),
        missing_data=calendar.missing_data,
    )


def _event_score(event: EventItem, days_until: int) -> float:
    base = {"high": 18.0, "medium": 10.0, "low": 4.0}.get(event.importance.lower(), 8.0)
    if days_until <= 1:
        return base + 5
    if days_until <= 3:
        return base + 2
    return base
