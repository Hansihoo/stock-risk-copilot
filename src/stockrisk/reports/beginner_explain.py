from __future__ import annotations

from typing import List

from stockrisk.models.risk import RiskFactor
from stockrisk.reports.context_builder import DailyContext


def build_beginner_explanation(context: DailyContext) -> List[str]:
    paragraphs = [
        "위험도는 특정 행동을 지시하는 숫자가 아니라, "
        "오늘 더 주의 깊게 확인해야 할 신호를 모아놓은 표시입니다.",
    ]

    top_factors = _representative_factors(context)
    if not top_factors:
        paragraphs.append(
            "현재 샘플 데이터 기준으로는 큰 위험 신호가 많지 않습니다. "
            "다만 데이터가 부족한 영역은 별도로 확인해야 합니다."
        )
        return paragraphs

    for factor in top_factors:
        if factor.source == "portfolio":
            paragraphs.append(
                "포트폴리오 집중 위험은 보유 종목이 한 종목, 섹터, 테마에 "
                "얼마나 몰려 있는지를 봅니다. %s" % factor.detail
            )
        elif factor.source == "events":
            paragraphs.append(
                "경제 이벤트는 발표 전후로 시장 가격이 크게 흔들릴 수 있어서 중요합니다. %s"
                % factor.detail
            )
        elif factor.source == "market":
            paragraphs.append(
                "시장 지표는 투자자들이 위험을 얼마나 크게 보고 있는지 보여주는 신호입니다. %s"
                % factor.detail
            )

    paragraphs.append(
        "특히 반도체, AI, 빅테크처럼 금리와 성장 기대에 민감한 종목이 많으면 "
        "CPI, 금리, 나스닥 흐름을 함께 봐야 합니다."
    )
    return paragraphs


def _representative_factors(context: DailyContext) -> List[RiskFactor]:
    selected: List[RiskFactor] = []
    for source in ["portfolio", "events", "market"]:
        for factor in context.risk.factors:
            if factor.source == source:
                selected.append(factor)
                break
    return selected
