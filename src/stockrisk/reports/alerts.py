from __future__ import annotations

from typing import List

from stockrisk.reports.context_builder import DailyContext


def render_alert_report(context: DailyContext) -> str:
    lines: List[str] = [
        "# Stock Risk Alerts",
        "",
        "- 생성 시각: `%s`" % context.generated_at,
        "- 기준일: `%s`" % context.today.isoformat(),
        "- 전체 위험도: **%s** (`%.2f/100`)" % (context.risk.grade, context.risk.total_score),
        "- 데이터 신뢰도: **%s** (`%.2f/100`)"
        % (context.data_quality.grade, context.data_quality.score),
        "",
        "## 즉시 확인할 알림",
        "",
    ]
    if context.alerts:
        for alert in context.alerts:
            lines.append("- **%s | %s**: %s" % (alert.level, alert.title, alert.detail))
    else:
        lines.append("- 현재 데이터 기준 즉시 확인할 알림은 제한적입니다.")

    weak_sources = [item for item in context.data_quality.items if item.score < 60]
    lines.extend(["", "## 데이터 품질 알림", ""])
    if weak_sources:
        for item in weak_sources:
            lines.append("- **%s**: %s" % (item.label, item.reason))
    else:
        lines.append("- 데이터 품질상 즉시 확인할 항목은 없습니다.")

    lines.extend(["", "## 위험 근거 알림", ""])
    if context.risk.factors:
        for factor in context.risk.factors[:5]:
            lines.append("- **%s**: %s" % (factor.title, factor.detail))
    else:
        lines.append("- 현재 입력 데이터 기준 주요 위험 근거가 제한적입니다.")

    lines.extend(
        [
            "",
            "## 주의",
            "",
            "이 알림은 위험 신호를 놓치지 않기 위한 개인용 점검 목록입니다. "
            "투자 행동을 지시하거나 미래 가격을 확정하지 않습니다.",
            "",
        ]
    )
    return "\n".join(lines)
