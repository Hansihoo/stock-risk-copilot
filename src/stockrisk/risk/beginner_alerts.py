from __future__ import annotations

from datetime import date
from typing import Iterable, List, Optional, Tuple

from stockrisk.models.alerts import BeginnerAlert
from stockrisk.models.events import EventCalendar
from stockrisk.models.filings import FilingSnapshot
from stockrisk.models.market import MarketSnapshot
from stockrisk.models.portfolio import Portfolio
from stockrisk.models.prices import PriceItem, PriceSnapshot
from stockrisk.models.risk import RiskBreakdown

LEVEL_RANK = {"관찰": 1, "주의": 2, "경계": 3}


def build_beginner_alerts(
    today: date,
    portfolio: Portfolio,
    event_calendar: EventCalendar,
    market_snapshot: MarketSnapshot,
    filing_snapshot: FilingSnapshot,
    price_snapshot: PriceSnapshot,
    risk: RiskBreakdown,
) -> Tuple[BeginnerAlert, ...]:
    alerts: List[BeginnerAlert] = []
    alerts.extend(_concentration_alerts(risk))
    alerts.extend(_event_alerts(today, event_calendar, portfolio))
    alerts.extend(_market_alerts(market_snapshot, risk))
    alerts.extend(_price_alerts(price_snapshot))
    alerts.extend(_filing_alerts(filing_snapshot))
    return _top_alerts(alerts, limit=3)


def _concentration_alerts(risk: RiskBreakdown) -> Tuple[BeginnerAlert, ...]:
    high_factors = [
        factor
        for factor in risk.factors
        if factor.source == "portfolio" and (factor.score >= 25 or factor.severity == "높음")
    ]
    if len(high_factors) < 2:
        return ()
    return (
        BeginnerAlert(
            level="경계",
            title="포트폴리오 집중도가 높습니다",
            detail="상위 위험 요인이 여러 개 같은 섹터나 테마에 몰려 있습니다.",
            check_items=("섹터별 비중", "테마별 비중", "가장 큰 보유 종목 비중"),
            tags=("portfolio", "concentration"),
        ),
    )


def _event_alerts(
    today: date, event_calendar: EventCalendar, portfolio: Portfolio
) -> Tuple[BeginnerAlert, ...]:
    alerts = []
    for event in event_calendar.events:
        days_until = (event.date - today).days
        if days_until < 0 or days_until > 3:
            continue
        if event.importance != "high":
            continue
        level = "경계" if days_until <= 1 else "주의"
        alerts.append(
            BeginnerAlert(
                level=level,
                title="%s 일정이 가깝습니다" % event.name,
                detail=(
                    "%s일 뒤 주요 일정이 있습니다. "
                    "성장주와 기술주는 발표 전후 변동성이 커질 수 있습니다."
                )
                % days_until,
                check_items=tuple(event.check_items)
                or tuple(holding.ticker for holding in portfolio.top_holdings(3)),
                tags=("event", event.category, event.region),
            )
        )
    return tuple(alerts)


def _market_alerts(
    market_snapshot: MarketSnapshot, risk: RiskBreakdown
) -> Tuple[BeginnerAlert, ...]:
    market_factors = [
        factor for factor in risk.factors if factor.source == "market" and factor.score >= 12
    ]
    if len(market_factors) < 2:
        return ()
    names = ", ".join(indicator.name for indicator in market_snapshot.indicators[:3])
    return (
        BeginnerAlert(
            level="주의",
            title="시장 스트레스 신호가 겹쳤습니다",
            detail="여러 시장 지표가 동시에 부담 구간입니다. 확인 지표: %s." % names,
            check_items=tuple(item for factor in market_factors for item in factor.check_items),
            tags=("market", "stress"),
        ),
    )


def _price_alerts(price_snapshot: PriceSnapshot) -> Tuple[BeginnerAlert, ...]:
    fx = _price_by_symbol(price_snapshot, "USD/KRW")
    if fx is None or fx.previous <= 0:
        return ()
    change_pct = ((fx.price - fx.previous) / fx.previous) * 100
    if change_pct < 1.0:
        return ()
    level = "경계" if change_pct >= 2.0 else "주의"
    return (
        BeginnerAlert(
            level=level,
            title="원/달러 환율 변동이 큽니다",
            detail=(
                "USD/KRW가 전일 대비 %.2f%% 움직였습니다. "
                "해외주식 매수 가능 수량과 평가금액에 영향을 줄 수 있습니다."
            )
            % change_pct,
            check_items=("USD/KRW", "해외주식 환전 기준가"),
            tags=("price", "fx"),
        ),
    )


def _filing_alerts(filing_snapshot: FilingSnapshot) -> Tuple[BeginnerAlert, ...]:
    if not filing_snapshot.filings:
        return ()
    first = filing_snapshot.filings[0]
    return (
        BeginnerAlert(
            level="관찰",
            title="보유 종목 신규 공시가 있습니다",
            detail="%s (%s)의 %s 공시가 감지되었습니다."
            % (first.company_name, first.ticker, first.form_type),
            check_items=("공시 제목", "공시 제출일", "보유 비중"),
            tags=("filing", first.ticker),
        ),
    )


def _top_alerts(alerts: Iterable[BeginnerAlert], limit: int) -> Tuple[BeginnerAlert, ...]:
    deduped: List[BeginnerAlert] = []
    seen = set()
    for alert in alerts:
        key = (alert.level, alert.title)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(alert)
    return tuple(
        sorted(deduped, key=lambda alert: LEVEL_RANK.get(alert.level, 0), reverse=True)[:limit]
    )


def _price_by_symbol(price_snapshot: PriceSnapshot, symbol: str) -> Optional[PriceItem]:
    for price in price_snapshot.prices:
        if price.symbol == symbol:
            return price
    return None
