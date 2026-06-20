from __future__ import annotations

from datetime import date
from typing import List

from stockrisk.models.filings import FilingItem, FilingSnapshot
from stockrisk.models.risk import RiskAssessment, RiskFactor, clamp_score, severity_from_score


def calculate_filing_risk(snapshot: FilingSnapshot, today: date) -> RiskAssessment:
    factors: List[RiskFactor] = []
    for filing in snapshot.filings:
        score = _filing_score(filing, today)
        if score <= 0:
            continue
        title = "%s %s 공시" % (filing.company_name, filing.form_type)
        detail = (
            "%s가 %s에 %s 공시를 제출했습니다. "
            "보유 종목 관련 신규 공시는 가격 변동이나 기대 변화로 이어질 수 있습니다."
        ) % (filing.company_name, filing.filing_date, filing.form_type)
        if filing.description:
            detail = "%s 설명: %s." % (detail, filing.description)
        factors.append(
            RiskFactor(
                source="filings",
                title=title,
                detail=detail,
                score=score,
                severity=severity_from_score(score),
                tags=(filing.form_type, filing.source),
                affected_tickers=(filing.ticker,),
                check_items=(
                    "%s %s %s 원문 확인" % (filing.company_name, filing.source, filing.form_type),
                ),
            )
        )

    return RiskAssessment(
        source="filings",
        score=clamp_score(sum(factor.score for factor in factors)),
        factors=tuple(factors),
        missing_data=snapshot.missing_data,
    )


def _filing_score(filing: FilingItem, today: date) -> float:
    days_old = _days_old(filing.filing_date, today)
    if days_old is None or days_old > 14:
        return 0

    base = {
        "8-K": 18.0,
        "6-K": 16.0,
        "10-K": 12.0,
        "10-Q": 10.0,
        "S-1": 16.0,
        "S-3": 14.0,
        "424B": 14.0,
        "4": 6.0,
    }.get(filing.form_type.upper(), 5.0)

    if days_old <= 1:
        return base + 4
    if days_old <= 7:
        return base + 2
    return base


def _days_old(value: str, today: date) -> int:
    try:
        filing_date = date.fromisoformat(value)
    except ValueError:
        return 999
    return (today - filing_date).days
