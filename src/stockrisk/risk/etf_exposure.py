from __future__ import annotations

from typing import List

from stockrisk.models.etf import ETFExposureReport, HiddenExposure
from stockrisk.models.risk import RiskAssessment, RiskFactor, clamp_score, severity_from_score


def calculate_etf_exposure_risk(report: ETFExposureReport) -> RiskAssessment:
    factors: List[RiskFactor] = []
    for exposure in report.exposures[:5]:
        score = _exposure_score(exposure)
        if score <= 0:
            continue
        factors.append(
            RiskFactor(
                source="etf_overlap",
                title="%s 실질 노출 확인" % exposure.name,
                detail=_detail(exposure),
                score=score,
                severity=severity_from_score(score),
                tags=("etf", "hidden_exposure"),
                affected_tickers=(exposure.ticker,),
                check_items=(
                    "%s 직접 보유와 ETF 내부 보유 중복 여부" % exposure.name,
                    "ETF 구성 종목 최신 비중",
                ),
            )
        )
    return RiskAssessment(
        source="etf_overlap",
        score=clamp_score(sum(factor.score for factor in factors)),
        factors=tuple(factors),
        missing_data=report.missing_data,
    )


def _exposure_score(exposure: HiddenExposure) -> float:
    if exposure.direct_weight > 0 and exposure.etf_weight > 0:
        return clamp_score(10.0 + min(exposure.total_weight, 30.0))
    if exposure.etf_weight >= 5:
        return clamp_score(5.0 + min(exposure.etf_weight, 15.0))
    return 0.0


def _detail(exposure: HiddenExposure) -> str:
    return (
        "{name}({ticker})은 직접 {direct:.2f}%, ETF 내부 추정 {etf:.2f}%로 "
        "실질 노출이 약 {total:.2f}%입니다. 포함 ETF: {etfs}."
    ).format(
        name=exposure.name,
        ticker=exposure.ticker,
        direct=exposure.direct_weight,
        etf=exposure.etf_weight,
        total=exposure.total_weight,
        etfs=", ".join(exposure.source_etfs),
    )
