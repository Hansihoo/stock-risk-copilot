from __future__ import annotations

from typing import Iterable, List

from stockrisk.reports.beginner_explain import build_beginner_explanation
from stockrisk.reports.context_builder import DailyContext


def render_daily_report(context: DailyContext) -> str:
    lines: List[str] = [
        "# Stock Risk Daily Report",
        "",
        "- 생성 시각: `%s`" % context.generated_at,
        "- 기준일: `%s`" % context.today.isoformat(),
        "- 전체 위험도: **%s** (`%.2f/100`)" % (context.risk.grade, context.risk.total_score),
        "",
        "## 오늘 포트폴리오 위험도",
        "",
        "오늘 포트폴리오 위험도는 **%s**입니다." % context.risk.grade,
        "",
        "점수 기여도:",
    ]
    for source, score in context.risk.contributions.items():
        lines.append("- %s: %.2f점" % (_source_label(source), score))

    lines.extend(["", "## 데이터 신뢰도", ""])
    lines.append(
        "- 데이터 신뢰도: **%s** (`%.2f/100`)"
        % (context.data_quality.grade, context.data_quality.score)
    )
    lines.append("- 요약: %s" % context.data_quality.summary)
    weak_quality_items = [
        quality_item for quality_item in context.data_quality.items if quality_item.score < 60
    ]
    if weak_quality_items:
        lines.append("- 우선 확인할 근거:")
        for quality_item in weak_quality_items[:4]:
            lines.append("  - %s: %s" % (quality_item.label, quality_item.reason))
    else:
        lines.append("- 핵심 근거는 현재 기준 큰 결함 없이 확인됩니다.")

    lines.extend(["", "## 초보자 경보", ""])
    if context.alerts:
        for alert in context.alerts:
            lines.append("- **%s | %s**: %s" % (alert.level, alert.title, alert.detail))
    else:
        lines.append("- 관찰 | 현재 데이터 기준 큰 경보는 제한적입니다.")

    lines.extend(["", "## 핵심 이유", ""])
    if context.risk.factors:
        for index, factor in enumerate(context.risk.factors[:6], start=1):
            lines.append("%s. **%s**: %s" % (index, factor.title, factor.detail))
    else:
        lines.append("1. 현재 입력된 데이터 기준으로 큰 위험 신호가 많지 않습니다.")

    lines.extend(["", "## 영향을 받을 수 있는 보유 종목", ""])
    if context.risk.affected_tickers:
        for ticker in context.risk.affected_tickers:
            holding = _holding_name(context, ticker)
            lines.append("- %s" % holding)
    else:
        lines.append("- 현재 데이터만으로 특정 종목을 좁히기 어렵습니다.")

    lines.extend(["", "## ETF 숨은 노출", ""])
    if context.etf_exposure.exposures:
        lines.append("ETF 내부 구성 종목을 보유 비중에 반영한 실질 노출 추정입니다.")
        for exposure in context.etf_exposure.exposures[:8]:
            lines.append(
                "- %s (%s): 직접 %.2f%% + ETF 내부 %.2f%% = 실질 %.2f%% / 포함 ETF %s"
                % (
                    exposure.name,
                    exposure.ticker,
                    exposure.direct_weight,
                    exposure.etf_weight,
                    exposure.total_weight,
                    ", ".join(exposure.source_etfs),
                )
            )
    elif context.etf_exposure.etf_symbols:
        lines.append(
            "- 보유 ETF는 있으나 fixture 기준 내부 구성 종목을 충분히 확인하지 못했습니다."
        )
    else:
        lines.append("- 현재 포트폴리오에는 fixture 기준으로 분석 가능한 보유 ETF가 없습니다.")

    lines.extend(["", "## 가격과 지정 예산 기준 가능 수량", ""])
    if context.price_snapshot.prices:
        lines.append("아래 값은 가격 fixture와 환율을 사용한 정수 주식 기준 계산입니다.")
        lines.append("")
        lines.append("### 가격")
        for price in context.price_snapshot.prices:
            if price.symbol == "USD/KRW":
                lines.append("- %s: %.2f원" % (price.name, price.price))
                continue
            lines.append(
                "- %s (%s): %.2f %s, 전일 대비 %.2f%%"
                % (
                    price.name,
                    price.symbol,
                    price.price,
                    price.currency,
                    _price_change_pct(price.price, price.previous),
                )
            )
        lines.extend(["", "### 지정 예산 기준 가능 수량"])
        for option in context.budget_options:
            lines.append(
                "- %s (%s): 약 %.0f원 / %s주 가능 / 예상 사용액 %.0f원"
                % (
                    option.name,
                    option.symbol,
                    option.unit_price_krw,
                    option.max_whole_shares,
                    option.estimated_cost_krw,
                )
            )
    else:
        lines.append("- 가격 데이터가 없어 가능 수량 계산을 생략했습니다.")

    lines.extend(["", "## 초보자용 설명", ""])
    for paragraph in build_beginner_explanation(context):
        lines.extend([paragraph, ""])

    lines.extend(["## 사실 / 해석 / 추정 / 모르는 것", "", "### 사실", ""])
    facts = _facts(context)
    lines.extend("- %s" % item for item in facts)

    lines.extend(["", "### 해석", ""])
    interpretations = _interpretations(context)
    lines.extend("- %s" % item for item in interpretations)

    lines.extend(["", "### 추정", ""])
    assumptions = _assumptions(context)
    lines.extend("- %s" % item for item in assumptions)

    lines.extend(["", "### 모르는 것", ""])
    unknowns = list(context.risk.missing_data) or ["추가로 표시할 부족한 데이터가 없습니다."]
    lines.extend("- %s" % item for item in unknowns)

    lines.extend(["", "## 오늘 확인할 것", ""])
    for check_item in _check_items(context):
        lines.append("- %s" % check_item)

    lines.extend(["", "## 부족한 데이터", ""])
    if context.risk.missing_data:
        for missing_item in context.risk.missing_data:
            lines.append("- %s" % missing_item)
    else:
        lines.append("- 현재 리포트 생성에 필요한 기본 데이터는 있습니다.")

    lines.extend(
        [
            "",
            "## 주의",
            "",
            "이 리포트는 위험 신호를 정리하는 개인용 브리핑입니다. "
            "투자 행동을 지시하거나 미래 가격을 확정하지 않습니다.",
            "",
        ]
    )
    lines.extend(["", "## 수집 실패 알림", ""])
    collection_issues = [evidence for evidence in context.evidence if evidence.status != "ok"]
    if collection_issues:
        for evidence in collection_issues:
            lines.append(
                "- **%s**: 상태 `%s`, 기준시점 `%s`, 항목 수 `%s`, 근거 `%s`"
                % (
                    evidence.label,
                    _status_label(evidence.status),
                    evidence.as_of or "없음",
                    evidence.item_count,
                    evidence.basis,
                )
            )
            for missing in evidence.missing_data:
                lines.append("  - 알림: %s" % missing)
    else:
        lines.append("- 수집 실패 또는 fallback으로 표시할 항목이 없습니다.")

    lines.extend(["", "## 근거 데이터", ""])
    for evidence in context.evidence:
        lines.append(
            "- **%s**: 상태 `%s`, 기준시점 `%s`, 항목 수 `%s`, 근거 `%s`"
            % (
                evidence.label,
                _status_label(evidence.status),
                evidence.as_of or "없음",
                evidence.item_count,
                evidence.basis,
            )
        )

    return "\n".join(lines)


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


def _status_label(status: str) -> str:
    return {
        "ok": "정상",
        "fallback": "fallback 사용",
        "partial": "부분 수집",
        "failed": "수집 실패",
        "not_collected": "미수집",
    }.get(status, status)


def _holding_name(context: DailyContext, ticker: str) -> str:
    for holding in context.portfolio.holdings:
        if holding.ticker == ticker:
            return "%s (%s, %.1f%%)" % (holding.name, holding.ticker, holding.weight)
    return ticker


def _facts(context: DailyContext) -> List[str]:
    facts = [
        "포트폴리오 비중 합계는 %.1f%%입니다." % context.portfolio.total_weight(),
        "가장 큰 보유 종목은 %s입니다."
        % _holding_name(context, context.portfolio.top_holdings(1)[0].ticker),
    ]
    for sector, weight in context.portfolio.weight_by_sector().items():
        facts.append("%s 섹터 비중은 %.1f%%입니다." % (sector, weight))
    if context.event_calendar.events:
        facts.append(
            "이번 주 fixture 기준 주요 이벤트는 %s개입니다." % len(context.event_calendar.events)
        )
    if context.market_snapshot.indicators:
        facts.append("시장 스냅샷 지표는 %s개입니다." % len(context.market_snapshot.indicators))
    if context.price_snapshot.prices:
        facts.append("가격 스냅샷 지표는 %s개입니다." % len(context.price_snapshot.prices))
    if context.budget_options:
        one_share_or_more = sum(
            1 for option in context.budget_options if option.max_whole_shares > 0
        )
        facts.append("지정 예산 기준 1주 이상 가능한 항목은 %s개입니다." % one_share_or_more)
    return facts


def _interpretations(context: DailyContext) -> List[str]:
    if not context.risk.factors:
        return ["현재 입력 데이터 기준으로 위험을 크게 높이는 요인이 제한적입니다."]
    return [factor.detail for factor in context.risk.factors[:4]]


def _assumptions(context: DailyContext) -> List[str]:
    assumptions = [
        "금리와 변동성 지표가 동시에 악화되면 기술주와 반도체주는 더 민감하게 반응할 수 있습니다.",
        "경제 이벤트의 실제 수치가 예상과 다르면 위험도는 빠르게 바뀔 수 있습니다.",
    ]
    if context.portfolio.warnings:
        assumptions.extend(context.portfolio.warnings)
    return assumptions


def _check_items(context: DailyContext) -> List[str]:
    items: List[str] = []
    for factor in context.risk.factors[:6]:
        items.extend(factor.check_items)
    items.extend(
        [
            "보유 종목 관련 공시",
            "리포트에 부족한 데이터로 표시된 항목",
            "지정 예산 기준 1주 이상 가능한 항목과 실제 체결 가능 가격",
        ]
    )
    return _unique(items)


def _price_change_pct(price: float, previous: float) -> float:
    if previous <= 0:
        return 0.0
    return ((price - previous) / previous) * 100


def _unique(items: Iterable[str]) -> List[str]:
    result: List[str] = []
    seen = set()
    for item in items:
        if item and item not in seen:
            seen.add(item)
            result.append(item)
    return result
