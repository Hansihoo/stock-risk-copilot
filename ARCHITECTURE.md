# Stock Risk Copilot Architecture

## Design Principle

계산과 설명을 분리한다.

- Python 코드는 데이터를 읽고, 검증하고, 점수를 계산하고, 보고서 입력 컨텍스트를 만든다.
- 리포트 생성기는 정해진 규칙에 따라 초보자용 설명을 만든다.
- 나중에 Codex Skill 또는 MCP를 붙일 때도 같은 컨텍스트를 재사용한다.

## Proposed Directory Structure

```text
stock-risk-copilot/
  AGENTS.md
  SPEC.md
  ARCHITECTURE.md
  IMPLEMENTATION_PLAN.md
  PROJECT_STATUS.md
  VERIFY.md
  RUNBOOK.md
  DATA_SOURCES.md
  pyproject.toml

  data/
    portfolio.csv
    private/
      portfolio.csv
    inbox/
    history/
    fixtures/
      events_week.json
      market_snapshot.json
      filings_recent.json
    cache/
      raw/

  logs/
    stockrisk.log
    stockrisk-events.jsonl

  reports/
    daily_report.md
    verification_report.md

  scripts/
    verify.ps1

  skills/
    stock-risk-analyst/
      SKILL.md

  src/
    stockrisk/
      __init__.py
      cli.py
      config.py
      logging_setup.py

      models/
        portfolio.py
        market.py
        events.py
        risk.py

      io/
        portfolio_reader.py
        json_store.py
        report_writer.py

      collectors/
        collect_prices.py
        collect_dart.py
        collect_sec.py
        collect_fred.py
        collect_events.py
        collect_news.py

      risk/
        portfolio_risk.py
        market_risk.py
        event_risk.py
        filing_risk.py
        news_risk.py
        risk_score.py

      reports/
        daily_report.py
        beginner_explain.py
        context_builder.py

      verify/
        report_checks.py
        smoke_checks.py

  tests/
    fixtures/
    test_portfolio_reader.py
    test_portfolio_risk.py
    test_risk_score.py
    test_daily_report.py
    test_cli.py
```

## Data Flow

```text
portfolio.csv
  -> portfolio_reader
  -> portfolio model validation
  -> concentration risk

fixtures / collectors
  -> market snapshot
  -> event calendar
  -> filings/news context
  -> market/event/filing/news risk

risk modules
  -> risk_score
  -> report context
  -> daily_report.md
  -> logs and verification report
```

## Module Responsibilities

| Module | Responsibility |
| --- | --- |
| `models/` | 타입이 있는 도메인 모델과 입력 검증 |
| `io/` | 파일 읽기/쓰기, CSV/JSON 처리 |
| `collectors/` | 외부 데이터 수집. 실패해도 앱 전체를 죽이지 않도록 처리 |
| `risk/` | 위험 점수 계산. 설명 가능한 규칙 기반 우선 |
| `reports/` | Markdown 리포트와 Codex용 컨텍스트 생성 |
| `verify/` | 리포트 필수 섹션, 금지 문구, 스모크 체크 |
| `cli.py` | 사용자 명령 진입점 |
| `logging_setup.py` | 일반 로그와 JSONL 이벤트 로그 설정 |

## Dependency Direction

비즈니스 로직은 외부 API에 직접 의존하지 않는다.

```text
CLI -> reports/risk/io -> models
collectors -> io/models
risk -> models only
reports -> models/risk results
```

이 구조를 지키면 외부 데이터 수집기가 실패해도 테스트와 핵심 계산이 안정적으로 유지된다.

## Failure Policy

외부 데이터 실패는 리포트 실패가 아니라 "데이터 부족"으로 처리한다.

예시:

- FRED 실패: 매크로 지표 부족
- OpenDART 실패: 한국 공시 데이터 부족
- SEC 실패: 미국 공시 데이터 부족
- 주가 데이터 실패: 가격 흐름 데이터 부족

치명적 오류는 아래처럼 제한한다.

- `portfolio.csv`가 없음
- `portfolio.csv` 형식이 잘못됨
- 출력 경로에 쓸 수 없음
- 내부 점수 계산이 불가능한 데이터 불일치
