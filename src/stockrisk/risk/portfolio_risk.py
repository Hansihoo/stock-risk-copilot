from __future__ import annotations

from typing import List, Tuple

from stockrisk.models.portfolio import Portfolio, PortfolioHolding
from stockrisk.models.risk import RiskAssessment, RiskFactor, clamp_score, severity_from_score


def calculate_portfolio_risk(portfolio: Portfolio) -> RiskAssessment:
    factors: List[RiskFactor] = []

    top_holding = portfolio.top_holdings(1)[0]
    top_score = _single_holding_score(top_holding.weight)
    if top_score > 0:
        factors.append(
            RiskFactor(
                source="portfolio",
                title="%s 비중이 큽니다" % top_holding.name,
                detail="%s 비중이 %.1f%%입니다. "
                "한 종목의 움직임이 전체 결과에 크게 반영될 수 있습니다."
                % (top_holding.name, top_holding.weight),
                score=top_score,
                severity=severity_from_score(top_score),
                tags=(top_holding.ticker, top_holding.sector, top_holding.theme),
                affected_tickers=(top_holding.ticker,),
                check_items=("%s 관련 공시와 실적 일정" % top_holding.name,),
            )
        )

    for sector, weight in portfolio.weight_by_sector().items():
        score = _group_score(weight)
        if score > 0:
            affected = _tickers_for(portfolio.holdings, sector=sector)
            factors.append(
                RiskFactor(
                    source="portfolio",
                    title="%s 섹터 비중이 높습니다" % sector,
                    detail="%s 섹터 비중이 %.1f%%입니다. "
                    "같은 섹터가 동시에 흔들릴 때 포트폴리오 변동성이 커질 수 있습니다."
                    % (sector, weight),
                    score=score,
                    severity=severity_from_score(score),
                    tags=(sector,),
                    affected_tickers=affected,
                    check_items=("%s 섹터 뉴스와 실적 발표" % sector,),
                )
            )

    for theme, weight in portfolio.weight_by_theme().items():
        score = _group_score(weight)
        if score > 0:
            affected = _tickers_for(portfolio.holdings, theme=theme)
            factors.append(
                RiskFactor(
                    source="portfolio",
                    title="%s 테마 비중이 높습니다" % theme,
                    detail="%s 테마 비중이 %.1f%%입니다. "
                    "한 테마에 기대가 몰려 있으면 같은 뉴스에 함께 반응할 수 있습니다."
                    % (theme, weight),
                    score=score,
                    severity=severity_from_score(score),
                    tags=(theme,),
                    affected_tickers=affected,
                    check_items=("%s 테마 관련 금리와 기술주 흐름" % theme,),
                )
            )

    score = clamp_score(sum(factor.score for factor in factors))
    return RiskAssessment(source="portfolio", score=score, factors=tuple(factors))


def _single_holding_score(weight: float) -> float:
    if weight >= 40:
        return 28
    if weight >= 30:
        return 20
    if weight >= 20:
        return 10
    return 0


def _group_score(weight: float) -> float:
    if weight >= 70:
        return 30
    if weight >= 50:
        return 22
    if weight >= 35:
        return 12
    return 0


def _tickers_for(
    holdings: Tuple[PortfolioHolding, ...], sector: str = "", theme: str = ""
) -> Tuple[str, ...]:
    tickers = [
        holding.ticker
        for holding in holdings
        if (sector and holding.sector == sector) or (theme and holding.theme == theme)
    ]
    return tuple(tickers)
