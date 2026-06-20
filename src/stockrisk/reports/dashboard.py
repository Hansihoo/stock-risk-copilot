from __future__ import annotations

from html import escape
from typing import List

import plotly.graph_objects as go
import plotly.io as pio

from stockrisk.reports.context_builder import DailyContext


def render_dashboard(context: DailyContext) -> str:
    figures = [
        _figure_html(_risk_waterfall(context), "risk-waterfall", include_plotlyjs=True),
        _figure_html(_portfolio_treemap(context), "portfolio-treemap"),
        _figure_html(_data_quality_bars(context), "data-quality-bars"),
        _figure_html(_event_timeline(context), "event-timeline"),
        _figure_html(_hidden_exposure_bars(context), "hidden-exposure-bars"),
    ]
    return "\n".join(
        [
            "<!doctype html>",
            '<html lang="ko">',
            "<head>",
            '<meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width, initial-scale=1">',
            "<title>Stock Risk Dashboard</title>",
            "<style>",
            _css(),
            "</style>",
            "</head>",
            "<body>",
            '<main class="page">',
            _header(context),
            '<section class="kpi-grid">',
            _kpi("전체 위험도", context.risk.grade, "%.2f/100" % context.risk.total_score),
            _kpi(
                "데이터 신뢰도",
                context.data_quality.grade,
                "%.2f/100" % context.data_quality.score,
            ),
            _kpi("보유 종목", "%s개" % len(context.portfolio.holdings), "포트폴리오 기준"),
            _kpi("초보자 경보", "%s개" % len(context.alerts), "관찰/주의/경계"),
            "</section>",
            '<section class="panel-grid">',
            _panel("위험 점수 분해", figures[0]),
            _panel("포트폴리오 노출 지도", figures[1]),
            _panel("데이터 신뢰도", figures[2]),
            _panel("이벤트 타임라인", figures[3]),
            _panel("ETF 숨은 노출", figures[4]),
            _panel("상위 위험 근거", _factor_list(context)),
            "</section>",
            "</main>",
            "</body>",
            "</html>",
        ]
    )


def _header(context: DailyContext) -> str:
    return (
        '<section class="header">'
        "<h1>Stock Risk Dashboard</h1>"
        "<p>기준일 %s · 생성 시각 %s</p>"
        "<p>%s</p>"
        "</section>"
    ) % (
        escape(context.today.isoformat()),
        escape(context.generated_at),
        escape(context.data_quality.summary),
    )


def _kpi(label: str, value: str, detail: str) -> str:
    return (
        '<article class="kpi"><span>%s</span><strong>%s</strong><small>%s</small></article>'
    ) % (escape(label), escape(value), escape(detail))


def _panel(title: str, body: str) -> str:
    return '<section class="panel"><h2>%s</h2>%s</section>' % (escape(title), body)


def _figure_html(fig: go.Figure, div_id: str, include_plotlyjs: bool = False) -> str:
    return pio.to_html(
        fig,
        include_plotlyjs=include_plotlyjs,
        full_html=False,
        div_id=div_id,
        config={"displayModeBar": False, "responsive": True},
    )


def _risk_waterfall(context: DailyContext) -> go.Figure:
    labels = [_source_label(source) for source in context.risk.contributions]
    values = list(context.risk.contributions.values())
    fig = go.Figure(
        data=[
            go.Bar(
                x=labels,
                y=values,
                marker_color=["#2563eb", "#0f766e", "#ca8a04", "#9333ea", "#64748b", "#dc2626"][
                    : len(values)
                ],
            )
        ]
    )
    fig.update_layout(
        yaxis_title="기여 점수",
        margin={"l": 40, "r": 20, "t": 20, "b": 60},
        height=330,
    )
    return fig


def _portfolio_treemap(context: DailyContext) -> go.Figure:
    labels: List[str] = ["포트폴리오"]
    parents: List[str] = [""]
    values: List[float] = [context.portfolio.total_weight()]
    for sector, weight in context.portfolio.weight_by_sector().items():
        labels.append(sector)
        parents.append("포트폴리오")
        values.append(weight)
    for holding in context.portfolio.holdings:
        labels.append("%s (%s)" % (holding.name, holding.ticker))
        parents.append(holding.sector)
        values.append(holding.weight)
    fig = go.Figure(data=[go.Treemap(labels=labels, parents=parents, values=values)])
    fig.update_layout(margin={"l": 10, "r": 10, "t": 10, "b": 10}, height=380)
    return fig


def _data_quality_bars(context: DailyContext) -> go.Figure:
    labels = [item.label for item in context.data_quality.items]
    values = [item.score for item in context.data_quality.items]
    colors = [_quality_color(value) for value in values]
    fig = go.Figure(data=[go.Bar(x=values, y=labels, orientation="h", marker_color=colors)])
    fig.update_layout(
        xaxis_title="신뢰도 점수",
        xaxis_range=[0, 100],
        margin={"l": 80, "r": 20, "t": 20, "b": 40},
        height=330,
    )
    return fig


def _event_timeline(context: DailyContext) -> go.Figure:
    events = context.event_calendar.events
    if not events:
        return _empty_figure("표시할 이벤트가 없습니다.")
    fig = go.Figure(
        data=[
            go.Scatter(
                x=[event.date.isoformat() for event in events],
                y=[event.region for event in events],
                mode="markers+text",
                text=[event.name for event in events],
                textposition="top center",
                marker={"size": [_importance_size(event.importance) for event in events]},
            )
        ]
    )
    fig.update_layout(margin={"l": 40, "r": 20, "t": 20, "b": 60}, height=320)
    return fig


def _hidden_exposure_bars(context: DailyContext) -> go.Figure:
    exposures = context.etf_exposure.exposures[:8]
    if not exposures:
        return _empty_figure("분석 가능한 보유 ETF가 없습니다.")
    fig = go.Figure(
        data=[
            go.Bar(
                name="직접 보유",
                x=[exposure.name for exposure in exposures],
                y=[exposure.direct_weight for exposure in exposures],
            ),
            go.Bar(
                name="ETF 내부",
                x=[exposure.name for exposure in exposures],
                y=[exposure.etf_weight for exposure in exposures],
            ),
        ]
    )
    fig.update_layout(
        barmode="stack",
        yaxis_title="실질 노출 비중",
        margin={"l": 40, "r": 20, "t": 20, "b": 80},
        height=340,
    )
    return fig


def _factor_list(context: DailyContext) -> str:
    items = []
    for factor in context.risk.factors[:6]:
        items.append(
            "<li><strong>%s</strong><span>%s</span></li>"
            % (escape(factor.title), escape(factor.detail))
        )
    if not items:
        items.append(
            "<li><strong>큰 위험 신호 없음</strong><span>현재 입력 데이터 기준입니다.</span></li>"
        )
    return '<ol class="factor-list">%s</ol>' % "".join(items)


def _empty_figure(message: str) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=message, x=0.5, y=0.5, showarrow=False)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(height=280, margin={"l": 20, "r": 20, "t": 20, "b": 20})
    return fig


def _source_label(source: str) -> str:
    return {
        "portfolio": "포트폴리오",
        "market": "시장",
        "events": "이벤트",
        "filings": "공시",
        "etf_overlap": "ETF",
        "prices": "가격",
        "news": "뉴스",
    }.get(source, source)


def _quality_color(value: float) -> str:
    if value >= 80:
        return "#16a34a"
    if value >= 60:
        return "#2563eb"
    if value >= 40:
        return "#ca8a04"
    return "#dc2626"


def _importance_size(importance: str) -> int:
    return {"high": 18, "medium": 13, "low": 9}.get(importance, 11)


def _css() -> str:
    return """
    :root {
      color-scheme: light;
      font-family: Inter, Segoe UI, system-ui, -apple-system, sans-serif;
      background: #f6f7f9;
      color: #18212f;
    }
    body { margin: 0; background: #f6f7f9; }
    .page { width: min(1380px, calc(100vw - 40px)); margin: 0 auto; padding: 28px 0 40px; }
    .header { margin-bottom: 20px; }
    .header h1 { margin: 0 0 8px; font-size: 32px; letter-spacing: 0; }
    .header p { margin: 4px 0; color: #526173; font-size: 14px; }
    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 12px;
      margin-bottom: 16px;
    }
    .kpi, .panel {
      background: #ffffff;
      border: 1px solid #d8dee8;
      border-radius: 8px;
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    }
    .kpi { padding: 16px; min-height: 86px; }
    .kpi span, .kpi small { display: block; color: #64748b; font-size: 13px; }
    .kpi strong { display: block; margin: 8px 0; font-size: 24px; letter-spacing: 0; }
    .panel-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
    .panel { overflow: hidden; }
    .panel h2 { margin: 0; padding: 14px 16px 4px; font-size: 17px; letter-spacing: 0; }
    .factor-list { margin: 8px 16px 18px; padding-left: 22px; }
    .factor-list li { margin: 12px 0; }
    .factor-list strong { display: block; font-size: 14px; }
    .factor-list span { display: block; color: #526173; font-size: 13px; line-height: 1.55; }
    @media (max-width: 900px) {
      .page { width: min(100vw - 24px, 760px); padding-top: 20px; }
      .kpi-grid, .panel-grid { grid-template-columns: 1fr; }
      .header h1 { font-size: 26px; }
    }
    """
