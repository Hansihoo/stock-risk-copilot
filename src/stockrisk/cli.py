from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Iterable, Optional

from stockrisk.collectors.etf_holdings import collect_etf_exposure
from stockrisk.collectors.fred import collect_fred_snapshot, fred_snapshot_to_market_snapshot
from stockrisk.collectors.official_calendar import collect_official_calendar
from stockrisk.collectors.opendart import collect_dart_filings
from stockrisk.collectors.prices import calculate_budget_options, collect_price_snapshot
from stockrisk.collectors.sec_edgar import collect_sec_filings
from stockrisk.collectors.status import build_source_statuses
from stockrisk.config import ProjectPaths
from stockrisk.io.json_store import load_event_calendar, load_market_snapshot
from stockrisk.io.portfolio_reader import PortfolioValidationError, read_portfolio
from stockrisk.io.report_writer import write_text
from stockrisk.io.sqlite_cache import SQLiteCache
from stockrisk.logging_setup import RunLogger
from stockrisk.reports.alerts import render_alert_report
from stockrisk.reports.context_builder import build_daily_context, context_to_dict
from stockrisk.reports.daily_report import render_daily_report
from stockrisk.reports.dashboard import render_dashboard
from stockrisk.risk.etf_exposure import calculate_etf_exposure_risk
from stockrisk.risk.filing_risk import calculate_filing_risk
from stockrisk.risk.market_risk import calculate_market_risk
from stockrisk.risk.portfolio_risk import calculate_portfolio_risk
from stockrisk.verify.report_checks import validate_report_text


def main(argv: Optional[Iterable[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    paths = ProjectPaths.from_root(args.root)
    logger = RunLogger.create(paths)
    logger.event("run_started", command=" ".join(sys.argv[1:] if argv is None else list(argv)))
    try:
        result = _dispatch(args, paths, logger)
        logger.event("run_completed", exit_code=result)
        return result
    except PortfolioValidationError as exc:
        logger.exception("run_failed", exc)
        print(str(exc), file=sys.stderr)
        return 2
    except Exception as exc:  # pragma: no cover - final safety net
        logger.exception("run_failed", exc)
        print("unexpected_error: %s" % exc, file=sys.stderr)
        return 1


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="stockrisk")
    parser.add_argument("--root", type=Path, default=Path("."), help="Project root directory.")
    subparsers = parser.add_subparsers(dest="area", required=True)

    portfolio_parser = subparsers.add_parser("portfolio")
    portfolio_sub = portfolio_parser.add_subparsers(dest="action", required=True)
    portfolio_sub.add_parser("summary")

    events_parser = subparsers.add_parser("events")
    events_sub = events_parser.add_subparsers(dest="action", required=True)
    events_sub.add_parser("week")
    official_parser = events_sub.add_parser("official")
    official_parser.add_argument(
        "--fixture", action="store_true", help="Use local calendar fixture."
    )
    official_parser.add_argument(
        "--live", action="store_true", help="Fetch live official calendars."
    )
    official_parser.add_argument("--today", help="Override today as YYYY-MM-DD.")

    macro_parser = subparsers.add_parser("macro")
    macro_sub = macro_parser.add_subparsers(dest="action", required=True)
    macro_sub.add_parser("snapshot")
    fred_parser = macro_sub.add_parser("fred")
    fred_parser.add_argument("--fixture", action="store_true", help="Use local FRED fixture data.")
    fred_parser.add_argument("--live", action="store_true", help="Fetch live FRED data.")

    report_parser = subparsers.add_parser("report")
    report_sub = report_parser.add_subparsers(dest="action", required=True)
    report_sub.add_parser("daily")

    context_parser = subparsers.add_parser("context")
    context_sub = context_parser.add_subparsers(dest="action", required=True)
    context_sub.add_parser("today")

    data_parser = subparsers.add_parser("data")
    data_sub = data_parser.add_subparsers(dest="action", required=True)
    data_sub.add_parser("health")

    dashboard_parser = subparsers.add_parser("dashboard")
    dashboard_sub = dashboard_parser.add_subparsers(dest="action", required=True)
    dashboard_sub.add_parser("build")

    alerts_parser = subparsers.add_parser("alerts")
    alerts_sub = alerts_parser.add_subparsers(dest="action", required=True)
    alerts_sub.add_parser("daily")

    sources_parser = subparsers.add_parser("sources")
    sources_sub = sources_parser.add_subparsers(dest="action", required=True)
    sources_sub.add_parser("status")

    etf_parser = subparsers.add_parser("etf")
    etf_sub = etf_parser.add_subparsers(dest="action", required=True)
    etf_sub.add_parser("exposure")

    filings_parser = subparsers.add_parser("filings")
    filings_sub = filings_parser.add_subparsers(dest="action", required=True)
    sec_parser = filings_sub.add_parser("sec")
    sec_parser.add_argument("--fixture", action="store_true", help="Use local SEC fixture data.")
    sec_parser.add_argument("--live", action="store_true", help="Fetch live SEC EDGAR data.")
    dart_parser = filings_sub.add_parser("dart")
    dart_parser.add_argument(
        "--fixture", action="store_true", help="Use local OpenDART fixture data."
    )
    dart_parser.add_argument("--live", action="store_true", help="Fetch live OpenDART data.")

    prices_parser = subparsers.add_parser("prices")
    prices_sub = prices_parser.add_subparsers(dest="action", required=True)
    snapshot_parser = prices_sub.add_parser("snapshot")
    snapshot_parser.add_argument(
        "--fixture", action="store_true", help="Use local price fixture data."
    )
    snapshot_parser.add_argument("--live", action="store_true", help="Fetch live price data.")
    snapshot_parser.add_argument(
        "--budget-krw",
        type=float,
        default=1_000_000,
        help="Budget in KRW for whole-share affordability calculation.",
    )

    return parser


def _dispatch(args: argparse.Namespace, paths: ProjectPaths, logger: RunLogger) -> int:
    if args.area == "portfolio" and args.action == "summary":
        return _portfolio_summary(paths, logger)
    if args.area == "events" and args.action == "week":
        return _events_week(paths, logger)
    if args.area == "events" and args.action == "official":
        return _events_official(args, paths, logger)
    if args.area == "macro" and args.action == "snapshot":
        return _macro_snapshot(paths, logger)
    if args.area == "macro" and args.action == "fred":
        return _macro_fred(args, paths, logger)
    if args.area == "report" and args.action == "daily":
        return _report_daily(paths, logger)
    if args.area == "context" and args.action == "today":
        return _context_today(paths, logger)
    if args.area == "data" and args.action == "health":
        return _data_health(paths, logger)
    if args.area == "dashboard" and args.action == "build":
        return _dashboard_build(paths, logger)
    if args.area == "alerts" and args.action == "daily":
        return _alerts_daily(paths, logger)
    if args.area == "sources" and args.action == "status":
        return _sources_status(paths, logger)
    if args.area == "etf" and args.action == "exposure":
        return _etf_exposure(paths, logger)
    if args.area == "filings" and args.action == "sec":
        return _filings_sec(args, paths, logger)
    if args.area == "filings" and args.action == "dart":
        return _filings_dart(args, paths, logger)
    if args.area == "prices" and args.action == "snapshot":
        return _prices_snapshot(args, paths, logger)
    raise ValueError("unknown_command")


def _portfolio_summary(paths: ProjectPaths, logger: RunLogger) -> int:
    logger.event("portfolio_summary_started")
    portfolio = read_portfolio(paths.portfolio_csv)
    assessment = calculate_portfolio_risk(portfolio)
    print("Portfolio Summary")
    print("=================")
    print("Total weight: %.2f%%" % portfolio.total_weight())
    print("")
    for holding in portfolio.top_holdings(20):
        detail = "- {name} ({ticker}): {weight:.1f}% / {sector} / {theme}".format(
            name=holding.name,
            ticker=holding.ticker,
            weight=holding.weight,
            sector=holding.sector,
            theme=holding.theme,
        )
        if holding.quantity > 0 and holding.current_value > 0:
            detail += (
                " / {quantity:g}주 / 평가 {value:.2f} {currency} / 손익 {return_pct:.1f}%"
            ).format(
                quantity=holding.quantity,
                value=holding.current_value,
                currency=holding.valuation_currency or holding.currency,
                return_pct=holding.unrealized_return_pct,
            )
            if holding.liquidity:
                detail += " / %s" % holding.liquidity
        print(detail)
    if portfolio.warnings:
        print("")
        print("Warnings:")
        for warning in portfolio.warnings:
            print("- %s" % warning)
    print("")
    print("Concentration risk score: %.2f/100" % assessment.score)
    for factor in assessment.factors:
        print("- [%s] %s" % (factor.severity, factor.detail))
    logger.event("portfolio_summary_completed", score=assessment.score)
    return 0


def _events_week(paths: ProjectPaths, logger: RunLogger) -> int:
    logger.event("events_week_started")
    calendar = load_event_calendar(paths.events_week_json)
    print("Weekly Events")
    print("=============")
    for event in calendar.events:
        print(
            "- {date} {name} ({importance}, {region}): {summary}".format(
                date=event.date.isoformat(),
                name=event.name,
                importance=event.importance,
                region=event.region,
                summary=event.summary,
            )
        )
    logger.event("events_week_completed", rows=len(calendar.events))
    return 0


def _events_official(args: argparse.Namespace, paths: ProjectPaths, logger: RunLogger) -> int:
    today = date.fromisoformat(args.today) if args.today else date.today()
    logger.event(
        "events_official_started",
        fixture=args.fixture,
        live=args.live,
        today=today.isoformat(),
    )
    calendar = collect_official_calendar(
        paths,
        today=today,
        use_fixture=bool(args.fixture),
        live=bool(args.live),
    )
    print("Official Events")
    print("===============")
    print("As of: %s" % calendar.as_of)
    print("Today: %s" % today.isoformat())
    print("")
    if calendar.events:
        for event in calendar.events:
            print(
                "- {date} {name} ({importance}, {region}): {summary}".format(
                    date=event.date.isoformat(),
                    name=event.name,
                    importance=event.importance,
                    region=event.region,
                    summary=event.summary,
                )
            )
    else:
        print("- 표시할 공식 일정이 없습니다.")
    if calendar.missing_data:
        print("")
        print("Missing data:")
        for item in calendar.missing_data:
            print("- %s" % item)
    logger.event(
        "events_official_completed",
        rows=len(calendar.events),
        missing=len(calendar.missing_data),
    )
    return 0


def _macro_snapshot(paths: ProjectPaths, logger: RunLogger) -> int:
    logger.event("macro_snapshot_started")
    snapshot = load_market_snapshot(paths.market_snapshot_json)
    print("Market Snapshot")
    print("===============")
    print("As of: %s" % snapshot.as_of)
    for indicator in snapshot.indicators:
        print(
            "- {name}: {value}{unit} (previous {previous}{unit}) / {signal} / {summary}".format(
                name=indicator.name,
                value=indicator.value,
                previous=indicator.previous,
                unit=indicator.unit,
                signal=indicator.risk_signal,
                summary=indicator.summary,
            )
        )
    if snapshot.missing_data:
        print("")
        print("Missing data:")
        for item in snapshot.missing_data:
            print("- %s" % item)
    logger.event("macro_snapshot_completed", rows=len(snapshot.indicators))
    return 0


def _macro_fred(args: argparse.Namespace, paths: ProjectPaths, logger: RunLogger) -> int:
    logger.event("macro_fred_started", fixture=args.fixture, live=args.live)
    snapshot = collect_fred_snapshot(
        paths,
        use_fixture=bool(args.fixture),
        live=bool(args.live),
    )
    market_snapshot = fred_snapshot_to_market_snapshot(snapshot)
    assessment = calculate_market_risk(market_snapshot)
    print("FRED Macro Snapshot")
    print("===================")
    print("As of: %s" % snapshot.as_of)
    print("Source: %s" % snapshot.source)
    if snapshot.fallback:
        print("Mode: fixture/fallback")
    print("")
    if snapshot.series:
        for series in snapshot.series:
            latest = series.observations[0] if series.observations else None
            previous = series.observations[1] if len(series.observations) > 1 else None
            if latest and previous:
                print(
                    "- {name}: {latest}{unit} ({date}, previous {previous}{unit})".format(
                        name=series.name,
                        latest=latest.value,
                        unit=series.unit,
                        date=latest.date,
                        previous=previous.value,
                    )
                )
            else:
                print("- %s: 관측치 부족" % series.name)
    else:
        print("- 표시할 FRED 지표가 없습니다.")
    print("")
    print("Macro risk score: %.2f/100" % assessment.score)
    for factor in assessment.factors:
        print("- [%s] %s" % (factor.severity, factor.detail))
    if market_snapshot.missing_data:
        print("")
        print("Missing data:")
        for item in market_snapshot.missing_data:
            print("- %s" % item)
    logger.event(
        "macro_fred_completed",
        rows=len(snapshot.series),
        missing=len(market_snapshot.missing_data),
        score=assessment.score,
    )
    return 0


def _report_daily(paths: ProjectPaths, logger: RunLogger) -> int:
    logger.event("report_write_started", file=paths.daily_report_md)
    context = build_daily_context(paths, today=date.today(), logger=logger)
    report = render_daily_report(context)
    issues = validate_report_text(report)
    if issues:
        logger.event("report_policy_failed", status="error", issues=issues)
        for issue in issues:
            print(issue, file=sys.stderr)
        return 3
    write_text(paths.daily_report_md, report)
    logger.event("report_written", file=paths.daily_report_md, bytes=len(report.encode("utf-8")))
    print("daily_report: %s" % paths.daily_report_md)
    return 0


def _context_today(paths: ProjectPaths, logger: RunLogger) -> int:
    logger.event("context_today_started")
    context = build_daily_context(paths, today=date.today(), logger=logger)
    print(json.dumps(context_to_dict(context), ensure_ascii=False, indent=2, sort_keys=True))
    logger.event("context_today_completed", score=context.risk.total_score)
    return 0


def _data_health(paths: ProjectPaths, logger: RunLogger) -> int:
    logger.event("data_health_started")
    context = build_daily_context(paths, today=date.today(), logger=logger)
    report = context.data_quality
    print("Data Health")
    print("===========")
    print("Score: %.2f/100 (%s)" % (report.score, report.grade))
    print("Summary: %s" % report.summary)
    print("")
    for item in report.items:
        print(
            "- {label}: {score:.2f}/100, status {status}, weight {weight:.1f}".format(
                label=item.label,
                score=item.score,
                status=item.status,
                weight=item.weight,
            )
        )
        print("  reason: %s" % item.reason)
        print("  basis: %s" % item.basis)
    logger.event(
        "data_health_completed",
        score=report.score,
        grade=report.grade,
        weak=sum(1 for item in report.items if item.score < 60),
    )
    return 0


def _dashboard_build(paths: ProjectPaths, logger: RunLogger) -> int:
    logger.event("dashboard_build_started", file=paths.dashboard_html)
    context = build_daily_context(paths, today=date.today(), logger=logger)
    html = render_dashboard(context)
    write_text(paths.dashboard_html, html)
    logger.event("dashboard_built", file=paths.dashboard_html, bytes=len(html.encode("utf-8")))
    print("dashboard: %s" % paths.dashboard_html)
    return 0


def _alerts_daily(paths: ProjectPaths, logger: RunLogger) -> int:
    logger.event("alerts_daily_started", file=paths.alerts_report_md)
    context = build_daily_context(paths, today=date.today(), logger=logger)
    report = render_alert_report(context)
    issues = validate_report_text(report)
    allowed_missing = [issue for issue in issues if issue.startswith("missing_section:")]
    policy_issues = [issue for issue in issues if not issue.startswith("missing_section:")]
    if policy_issues:
        logger.event("alerts_policy_failed", status="error", issues=policy_issues)
        for issue in policy_issues:
            print(issue, file=sys.stderr)
        return 3
    write_text(paths.alerts_report_md, report)
    logger.event(
        "alerts_daily_written",
        file=paths.alerts_report_md,
        bytes=len(report.encode("utf-8")),
        skipped_report_sections=len(allowed_missing),
    )
    print("alerts: %s" % paths.alerts_report_md)
    return 0


def _sources_status(paths: ProjectPaths, logger: RunLogger) -> int:
    logger.event("sources_status_started")
    paths.ensure_runtime_dirs()
    SQLiteCache(paths.cache_db).initialize()
    statuses = build_source_statuses()
    print("Source Status")
    print("=============")
    print("Cache DB: %s" % paths.cache_db)
    print("")
    for status in statuses:
        mark = "ready" if status.available else status.status
        print("- {name}: {mark}".format(name=status.name, mark=mark))
        print("  purpose: %s" % status.purpose)
        print("  detail: %s" % status.detail)
        if status.required_env:
            print("  env: %s" % ", ".join(status.required_env))
        print("  next: %s" % status.next_step)
    logger.event(
        "sources_status_completed",
        ready=sum(1 for status in statuses if status.available),
        total=len(statuses),
    )
    return 0


def _etf_exposure(paths: ProjectPaths, logger: RunLogger) -> int:
    logger.event("etf_exposure_started")
    portfolio = read_portfolio(paths.portfolio_csv)
    report = collect_etf_exposure(paths, portfolio)
    assessment = calculate_etf_exposure_risk(report)
    print("ETF Hidden Exposure")
    print("===================")
    print("As of: %s" % report.as_of)
    print("Source: %s" % report.source)
    if report.fallback:
        print("Mode: fixture/fallback")
    print("")
    if report.etf_symbols:
        print("Portfolio ETFs: %s" % ", ".join(report.etf_symbols))
    else:
        print("Portfolio ETFs: none detected in fixture registry")
    print("")
    if report.exposures:
        for exposure in report.exposures:
            print(
                (
                    "- {name} ({ticker}): direct {direct:.2f}% + ETF {etf:.2f}% "
                    "= {total:.2f}% [{sources}]"
                ).format(
                    name=exposure.name,
                    ticker=exposure.ticker,
                    direct=exposure.direct_weight,
                    etf=exposure.etf_weight,
                    total=exposure.total_weight,
                    sources=", ".join(exposure.source_etfs),
                )
            )
    else:
        print("- 표시할 ETF 내부 노출이 없습니다.")
    print("")
    print("ETF overlap risk score: %.2f/100" % assessment.score)
    for factor in assessment.factors:
        print("- [%s] %s" % (factor.severity, factor.detail))
    if report.missing_data:
        print("")
        print("Missing data:")
        for item in report.missing_data:
            print("- %s" % item)
    logger.event(
        "etf_exposure_completed",
        rows=len(report.exposures),
        etfs=len(report.etf_symbols),
        score=assessment.score,
    )
    return 0


def _filings_sec(args: argparse.Namespace, paths: ProjectPaths, logger: RunLogger) -> int:
    logger.event("filings_sec_started", fixture=args.fixture, live=args.live)
    portfolio = read_portfolio(paths.portfolio_csv)
    snapshot = collect_sec_filings(
        paths,
        portfolio,
        use_fixture=bool(args.fixture),
        live=bool(args.live),
    )
    assessment = calculate_filing_risk(snapshot, date.today())
    print("SEC EDGAR Filings")
    print("=================")
    print("As of: %s" % snapshot.as_of)
    print("Source: %s" % snapshot.source)
    if snapshot.fallback:
        print("Mode: fixture/fallback")
    print("")
    if snapshot.filings:
        for filing in snapshot.filings:
            print(
                "- {company} ({ticker}) {date} {form}: {description} [{accession}]".format(
                    company=filing.company_name,
                    ticker=filing.ticker,
                    date=filing.filing_date,
                    form=filing.form_type,
                    description=filing.description or filing.primary_document,
                    accession=filing.accession_number,
                )
            )
    else:
        print("- 표시할 SEC filing이 없습니다.")
    print("")
    print("Filing risk score: %.2f/100" % assessment.score)
    for factor in assessment.factors:
        print("- [%s] %s" % (factor.severity, factor.detail))
    if snapshot.missing_data:
        print("")
        print("Missing data:")
        for item in snapshot.missing_data:
            print("- %s" % item)
    logger.event(
        "filings_sec_completed",
        rows=len(snapshot.filings),
        missing=len(snapshot.missing_data),
        score=assessment.score,
    )
    return 0


def _filings_dart(args: argparse.Namespace, paths: ProjectPaths, logger: RunLogger) -> int:
    logger.event("filings_dart_started", fixture=args.fixture, live=args.live)
    portfolio = read_portfolio(paths.portfolio_csv)
    snapshot = collect_dart_filings(
        paths,
        portfolio,
        use_fixture=bool(args.fixture),
        live=bool(args.live),
    )
    assessment = calculate_filing_risk(snapshot, date.today())
    print("OpenDART Filings")
    print("================")
    print("As of: %s" % snapshot.as_of)
    print("Source: %s" % snapshot.source)
    if snapshot.fallback:
        print("Mode: fixture/fallback")
    print("")
    if snapshot.filings:
        for filing in snapshot.filings:
            print(
                "- {company} ({ticker}) {date} {form}: {description} [{accession}]".format(
                    company=filing.company_name,
                    ticker=filing.ticker,
                    date=filing.filing_date,
                    form=filing.form_type,
                    description=filing.description or filing.primary_document,
                    accession=filing.accession_number,
                )
            )
    else:
        print("- 표시할 OpenDART 공시가 없습니다.")
    print("")
    print("Filing risk score: %.2f/100" % assessment.score)
    for factor in assessment.factors:
        print("- [%s] %s" % (factor.severity, factor.detail))
    if snapshot.missing_data:
        print("")
        print("Missing data:")
        for item in snapshot.missing_data:
            print("- %s" % item)
    logger.event(
        "filings_dart_completed",
        rows=len(snapshot.filings),
        missing=len(snapshot.missing_data),
        score=assessment.score,
    )
    return 0


def _prices_snapshot(args: argparse.Namespace, paths: ProjectPaths, logger: RunLogger) -> int:
    logger.event(
        "prices_snapshot_started",
        fixture=args.fixture,
        live=args.live,
        budget_krw=args.budget_krw,
    )
    snapshot = collect_price_snapshot(
        paths,
        use_fixture=bool(args.fixture),
        live=bool(args.live),
    )
    options = calculate_budget_options(snapshot, budget_krw=float(args.budget_krw))
    print("Price Snapshot")
    print("==============")
    print("As of: %s" % snapshot.as_of)
    print("Source: %s" % snapshot.source)
    if snapshot.fallback:
        print("Mode: fixture/fallback")
    print("")
    if snapshot.prices:
        print("Prices:")
        for price in snapshot.prices:
            change_pct = 0.0
            if price.previous > 0:
                change_pct = ((price.price - price.previous) / price.previous) * 100
            print(
                (
                    "- {name} ({symbol}): {price:.2f} {currency} / change {change:.2f}% / {source}"
                ).format(
                    name=price.name,
                    symbol=price.symbol,
                    price=price.price,
                    currency=price.currency,
                    change=change_pct,
                    source=price.source,
                )
            )
    else:
        print("- No price rows available.")
    print("")
    print("Budget Options: %.0f KRW" % float(args.budget_krw))
    if options:
        for option in options:
            print(
                (
                    "- {name} ({symbol}): unit {unit:.0f} KRW / "
                    "max {shares} shares / cost {cost:.0f} KRW"
                ).format(
                    name=option.name,
                    symbol=option.symbol,
                    unit=option.unit_price_krw,
                    shares=option.max_whole_shares,
                    cost=option.estimated_cost_krw,
                )
            )
    else:
        print("- No budget options available.")
    if snapshot.missing_data:
        print("")
        print("Missing data:")
        for item in snapshot.missing_data:
            print("- %s" % item)
    logger.event(
        "prices_snapshot_completed",
        rows=len(snapshot.prices),
        options=len(options),
        missing=len(snapshot.missing_data),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
