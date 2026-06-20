from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, Dict, Optional

from stockrisk.collectors.etf_holdings import collect_etf_exposure
from stockrisk.collectors.prices import calculate_budget_options, collect_price_snapshot
from stockrisk.collectors.sec_edgar import collect_sec_filings
from stockrisk.config import ProjectPaths
from stockrisk.io.json_store import DataFileError, load_event_calendar, load_market_snapshot
from stockrisk.io.portfolio_reader import read_portfolio
from stockrisk.logging_setup import RunLogger, utc_now
from stockrisk.models.alerts import BeginnerAlert
from stockrisk.models.collectors import DataQualityReport, EvidenceRecord
from stockrisk.models.etf import ETFExposureReport
from stockrisk.models.events import EventCalendar
from stockrisk.models.filings import FilingSnapshot
from stockrisk.models.market import MarketSnapshot
from stockrisk.models.portfolio import Portfolio
from stockrisk.models.prices import BudgetOption, PriceSnapshot
from stockrisk.models.risk import RiskAssessment, RiskBreakdown
from stockrisk.risk.beginner_alerts import build_beginner_alerts
from stockrisk.risk.data_quality import calculate_data_quality
from stockrisk.risk.etf_exposure import calculate_etf_exposure_risk
from stockrisk.risk.event_risk import calculate_event_risk
from stockrisk.risk.filing_risk import calculate_filing_risk
from stockrisk.risk.market_risk import calculate_market_risk
from stockrisk.risk.portfolio_risk import calculate_portfolio_risk
from stockrisk.risk.risk_score import aggregate_risk


@dataclass(frozen=True)
class DailyContext:
    generated_at: str
    today: date
    portfolio: Portfolio
    event_calendar: EventCalendar
    market_snapshot: MarketSnapshot
    filing_snapshot: FilingSnapshot
    price_snapshot: PriceSnapshot
    etf_exposure: ETFExposureReport
    budget_options: tuple[BudgetOption, ...]
    alerts: tuple[BeginnerAlert, ...]
    evidence: tuple[EvidenceRecord, ...]
    data_quality: DataQualityReport
    assessments: tuple
    risk: RiskBreakdown


def build_daily_context(
    paths: ProjectPaths, today: Optional[date] = None, logger: Optional[RunLogger] = None
) -> DailyContext:
    paths.ensure_runtime_dirs()
    current_date = today or date.today()
    if logger:
        logger.event("portfolio_load_started", file=paths.portfolio_csv)
    portfolio = read_portfolio(paths.portfolio_csv)
    if logger:
        logger.event(
            "portfolio_loaded", rows=len(portfolio.holdings), total_weight=portfolio.total_weight()
        )

    event_calendar, event_missing = _load_events(paths, logger)
    market_snapshot, market_missing = _load_market(paths, logger)
    filing_snapshot = _load_sec_filings(paths, portfolio, logger)
    price_snapshot = _load_price_snapshot(paths, logger)
    etf_exposure = _load_etf_exposure(paths, portfolio, logger)
    budget_options = calculate_budget_options(price_snapshot, budget_krw=1_000_000)

    portfolio_assessment = calculate_portfolio_risk(portfolio)
    event_assessment = calculate_event_risk(event_calendar, portfolio, current_date)
    market_assessment = calculate_market_risk(market_snapshot)
    filing_assessment = calculate_filing_risk(filing_snapshot, current_date)
    etf_assessment = calculate_etf_exposure_risk(etf_exposure)
    price_assessment = RiskAssessment(
        source="prices",
        score=0,
        factors=(),
        missing_data=price_snapshot.missing_data,
    )
    news_assessment = RiskAssessment(
        source="news",
        score=0,
        factors=(),
        missing_data=("뉴스 감성 데이터",),
    )

    if event_missing:
        event_assessment = RiskAssessment(
            source="events",
            score=event_assessment.score,
            factors=event_assessment.factors,
            missing_data=event_assessment.missing_data + tuple(event_missing),
        )
    if market_missing:
        market_assessment = RiskAssessment(
            source="market",
            score=market_assessment.score,
            factors=market_assessment.factors,
            missing_data=market_assessment.missing_data + tuple(market_missing),
        )

    assessments = (
        portfolio_assessment,
        market_assessment,
        event_assessment,
        filing_assessment,
        etf_assessment,
        price_assessment,
        news_assessment,
    )
    risk = aggregate_risk(assessments, portfolio)
    alerts = build_beginner_alerts(
        current_date,
        portfolio,
        event_calendar,
        market_snapshot,
        filing_snapshot,
        price_snapshot,
        risk,
    )
    evidence = _build_evidence_records(
        paths,
        portfolio,
        event_calendar,
        market_snapshot,
        filing_snapshot,
        price_snapshot,
        event_missing,
        market_missing,
    )
    data_quality = calculate_data_quality(evidence)
    if logger:
        logger.event(
            "risk_score_calculated",
            score=risk.total_score,
            grade=risk.grade,
            alerts=len(alerts),
            data_quality_score=data_quality.score,
            data_quality_grade=data_quality.grade,
        )

    return DailyContext(
        generated_at=utc_now().isoformat(),
        today=current_date,
        portfolio=portfolio,
        event_calendar=event_calendar,
        market_snapshot=market_snapshot,
        filing_snapshot=filing_snapshot,
        price_snapshot=price_snapshot,
        etf_exposure=etf_exposure,
        budget_options=budget_options,
        alerts=alerts,
        evidence=evidence,
        data_quality=data_quality,
        assessments=assessments,
        risk=risk,
    )


def context_to_dict(context: DailyContext) -> Dict[str, Any]:
    return {
        "generated_at": context.generated_at,
        "today": context.today.isoformat(),
        "risk": {
            "total_score": context.risk.total_score,
            "grade": context.risk.grade,
            "contributions": context.risk.contributions,
            "missing_data": list(context.risk.missing_data),
        },
        "collection_failures": [
            {
                "source": evidence.source,
                "label": evidence.label,
                "status": evidence.status,
                "missing_data": list(evidence.missing_data),
                "fallback": evidence.fallback,
            }
            for evidence in context.evidence
            if evidence.status != "ok"
        ],
        "data_quality": {
            "score": context.data_quality.score,
            "grade": context.data_quality.grade,
            "summary": context.data_quality.summary,
            "items": [
                {
                    "source": item.source,
                    "label": item.label,
                    "status": item.status,
                    "score": item.score,
                    "weight": item.weight,
                    "reason": item.reason,
                    "as_of": item.as_of,
                    "basis": item.basis,
                    "fallback": item.fallback,
                }
                for item in context.data_quality.items
            ],
        },
        "evidence": [
            {
                "source": evidence.source,
                "label": evidence.label,
                "status": evidence.status,
                "as_of": evidence.as_of,
                "item_count": evidence.item_count,
                "basis": evidence.basis,
                "fallback": evidence.fallback,
                "missing_data": list(evidence.missing_data),
            }
            for evidence in context.evidence
        ],
        "portfolio": [
            {
                "ticker": holding.ticker,
                "name": holding.name,
                "market": holding.market,
                "sector": holding.sector,
                "theme": holding.theme,
                "weight": holding.weight,
                "currency": holding.currency,
            }
            for holding in context.portfolio.holdings
        ],
        "top_factors": [
            {
                "source": factor.source,
                "title": factor.title,
                "detail": factor.detail,
                "score": factor.score,
                "severity": factor.severity,
                "affected_tickers": list(factor.affected_tickers),
                "check_items": list(factor.check_items),
            }
            for factor in context.risk.factors[:8]
        ],
        "filings": [
            {
                "ticker": filing.ticker,
                "company_name": filing.company_name,
                "form_type": filing.form_type,
                "filing_date": filing.filing_date,
                "accession_number": filing.accession_number,
                "description": filing.description,
            }
            for filing in context.filing_snapshot.filings[:10]
        ],
        "etf_exposure": [
            {
                "ticker": exposure.ticker,
                "name": exposure.name,
                "direct_weight": exposure.direct_weight,
                "etf_weight": exposure.etf_weight,
                "total_weight": exposure.total_weight,
                "source_etfs": list(exposure.source_etfs),
                "sector": exposure.sector,
                "theme": exposure.theme,
            }
            for exposure in context.etf_exposure.exposures[:20]
        ],
        "prices": [
            {
                "symbol": price.symbol,
                "name": price.name,
                "market": price.market,
                "currency": price.currency,
                "price": price.price,
                "previous": price.previous,
                "as_of": price.as_of,
                "source": price.source,
            }
            for price in context.price_snapshot.prices[:20]
        ],
        "budget_options": [
            {
                "symbol": option.symbol,
                "name": option.name,
                "currency": option.currency,
                "unit_price_krw": option.unit_price_krw,
                "max_whole_shares": option.max_whole_shares,
                "estimated_cost_krw": option.estimated_cost_krw,
            }
            for option in context.budget_options[:20]
        ],
        "alerts": [
            {
                "level": alert.level,
                "title": alert.title,
                "detail": alert.detail,
                "check_items": list(alert.check_items),
                "tags": list(alert.tags),
            }
            for alert in context.alerts
        ],
        "visuals": _visual_payload(context),
    }


def _load_events(paths: ProjectPaths, logger: Optional[RunLogger]) -> tuple:
    try:
        if logger:
            logger.event("events_load_started", file=paths.events_week_json)
        calendar = load_event_calendar(paths.events_week_json)
        if logger:
            logger.event("events_loaded", rows=len(calendar.events))
        return calendar, []
    except DataFileError as exc:
        if logger:
            logger.exception("events_load_failed", exc)
        return EventCalendar(as_of="", events=(), missing_data=("이번 주 경제 이벤트",)), [str(exc)]


def _load_market(paths: ProjectPaths, logger: Optional[RunLogger]) -> tuple:
    try:
        if logger:
            logger.event("market_snapshot_load_started", file=paths.market_snapshot_json)
        snapshot = load_market_snapshot(paths.market_snapshot_json)
        if logger:
            logger.event("market_snapshot_loaded", rows=len(snapshot.indicators))
        return snapshot, []
    except DataFileError as exc:
        if logger:
            logger.exception("market_snapshot_load_failed", exc)
        return MarketSnapshot(as_of="", indicators=(), missing_data=("시장 위험 지표",)), [str(exc)]


def _load_sec_filings(
    paths: ProjectPaths, portfolio: Portfolio, logger: Optional[RunLogger]
) -> FilingSnapshot:
    if logger:
        logger.event("sec_filings_load_started")
    snapshot = collect_sec_filings(paths, portfolio, use_fixture=False, live=False)
    if logger:
        logger.event(
            "sec_filings_loaded",
            rows=len(snapshot.filings),
            missing=len(snapshot.missing_data),
            fallback=snapshot.fallback,
        )
    return snapshot


def _load_price_snapshot(paths: ProjectPaths, logger: Optional[RunLogger]) -> PriceSnapshot:
    if logger:
        logger.event("price_snapshot_load_started")
    snapshot = collect_price_snapshot(paths, use_fixture=True, live=False)
    if logger:
        logger.event(
            "price_snapshot_loaded",
            rows=len(snapshot.prices),
            missing=len(snapshot.missing_data),
            fallback=snapshot.fallback,
        )
    return snapshot


def _load_etf_exposure(
    paths: ProjectPaths, portfolio: Portfolio, logger: Optional[RunLogger]
) -> ETFExposureReport:
    if logger:
        logger.event("etf_exposure_load_started")
    report = collect_etf_exposure(paths, portfolio)
    if logger:
        logger.event(
            "etf_exposure_loaded",
            rows=len(report.exposures),
            etfs=len(report.etf_symbols),
            missing=len(report.missing_data),
            fallback=report.fallback,
        )
    return report


def _build_evidence_records(
    paths: ProjectPaths,
    portfolio: Portfolio,
    event_calendar: EventCalendar,
    market_snapshot: MarketSnapshot,
    filing_snapshot: FilingSnapshot,
    price_snapshot: PriceSnapshot,
    event_missing: list,
    market_missing: list,
) -> tuple[EvidenceRecord, ...]:
    event_missing_data = event_calendar.missing_data + tuple(str(item) for item in event_missing)
    market_missing_data = market_snapshot.missing_data + tuple(str(item) for item in market_missing)
    return (
        EvidenceRecord(
            source="portfolio",
            label="포트폴리오",
            status="ok",
            as_of="current file",
            item_count=len(portfolio.holdings),
            basis=str(paths.portfolio_csv),
        ),
        EvidenceRecord(
            source="events",
            label="경제 일정",
            status=_collection_status(len(event_calendar.events), False, event_missing_data),
            as_of=event_calendar.as_of,
            item_count=len(event_calendar.events),
            basis=str(paths.events_week_json),
            missing_data=event_missing_data,
        ),
        EvidenceRecord(
            source="market",
            label="시장 지표",
            status=_collection_status(len(market_snapshot.indicators), False, market_missing_data),
            as_of=market_snapshot.as_of,
            item_count=len(market_snapshot.indicators),
            basis=str(paths.market_snapshot_json),
            missing_data=market_missing_data,
        ),
        EvidenceRecord(
            source="filings",
            label="미국 공시",
            status=_collection_status(
                len(filing_snapshot.filings), filing_snapshot.fallback, filing_snapshot.missing_data
            ),
            as_of=filing_snapshot.as_of,
            item_count=len(filing_snapshot.filings),
            basis=filing_snapshot.source,
            fallback=filing_snapshot.fallback,
            missing_data=filing_snapshot.missing_data,
        ),
        EvidenceRecord(
            source="prices",
            label="가격/환율",
            status=_collection_status(
                len(price_snapshot.prices), price_snapshot.fallback, price_snapshot.missing_data
            ),
            as_of=price_snapshot.as_of,
            item_count=len(price_snapshot.prices),
            basis=price_snapshot.source,
            fallback=price_snapshot.fallback,
            missing_data=price_snapshot.missing_data,
        ),
        EvidenceRecord(
            source="news",
            label="뉴스/시사",
            status="not_collected",
            as_of="",
            item_count=0,
            basis="not configured",
            missing_data=("뉴스 감성 데이터",),
        ),
    )


def _collection_status(item_count: int, fallback: bool, missing_data: tuple[str, ...]) -> str:
    if missing_data and item_count == 0:
        return "failed"
    if missing_data:
        return "partial"
    if fallback:
        return "fallback"
    return "ok"


def _visual_payload(context: DailyContext) -> Dict[str, Any]:
    return {
        "risk_waterfall": [
            {
                "source": source,
                "label": _source_label(source),
                "score": score,
            }
            for source, score in context.risk.contributions.items()
        ],
        "portfolio_exposure": _portfolio_exposure_payload(context),
        "data_quality_bars": [
            {
                "source": item.source,
                "label": item.label,
                "score": item.score,
                "status": item.status,
                "weight": item.weight,
            }
            for item in context.data_quality.items
        ],
        "event_timeline": [
            {
                "date": event.date.isoformat(),
                "name": event.name,
                "importance": event.importance,
                "region": event.region,
            }
            for event in context.event_calendar.events
        ],
        "hidden_exposure": [
            {
                "ticker": exposure.ticker,
                "label": exposure.name,
                "direct_weight": exposure.direct_weight,
                "etf_weight": exposure.etf_weight,
                "total_weight": exposure.total_weight,
                "source_etfs": list(exposure.source_etfs),
            }
            for exposure in context.etf_exposure.exposures[:10]
        ],
    }


def _portfolio_exposure_payload(context: DailyContext) -> list[Dict[str, Any]]:
    rows: list[Dict[str, Any]] = []
    for holding in context.portfolio.holdings:
        rows.append(
            {
                "type": "holding",
                "label": holding.name,
                "ticker": holding.ticker,
                "weight": holding.weight,
                "sector": holding.sector,
                "theme": holding.theme,
            }
        )
    for sector, weight in context.portfolio.weight_by_sector().items():
        rows.append({"type": "sector", "label": sector, "weight": weight})
    for theme, weight in context.portfolio.weight_by_theme().items():
        rows.append({"type": "theme", "label": theme, "weight": weight})
    return rows


def _source_label(source: str) -> str:
    return {
        "portfolio": "포트폴리오 집중",
        "market": "시장 위험",
        "events": "이벤트 위험",
        "filings": "공시/실적",
        "etf_overlap": "ETF 숨은 노출",
        "prices": "가격/예산 계산",
        "news": "뉴스/시사",
    }.get(source, source)
