# Stock Risk Copilot Implementation Plan

## Operating Model

이 프로젝트는 문서와 코드가 계속 동기화되는 방식으로 개발한다.

개발 루프는 `DEVELOPMENT_WORKFLOW.md`를 따른다.

각 마일스톤은 아래 조건을 만족해야 완료된다.

- 구현 범위가 `SPEC.md`와 일치한다.
- 관련 테스트가 있다.
- `scripts/verify.ps1` 또는 해당 단계의 임시 검증 명령을 통과한다.
- 실패/수정/남은 작업이 `PROJECT_STATUS.md`에 반영된다.

## Milestone 0: Project Foundation

목표: 개발과 검증이 가능한 Python 프로젝트 뼈대를 만든다.

작업:

- `pyproject.toml` 작성
- `src/stockrisk/` 패키지 생성
- `tests/` 생성
- `scripts/verify.ps1` 생성
- `reports/verification_report.md` 초기 생성
- 기본 로깅 설정 설계

검증:

```powershell
python -m pytest
python -m ruff check .
python -m ruff format --check .
python -m mypy src
```

완료 기준:

- 빈 기능 상태에서도 검증 스크립트가 실행된다.
- 검증 실패 시 사람이 읽을 수 있는 오류가 남는다.

## Milestone 1: Portfolio Input

목표: `data/portfolio.csv`를 안정적으로 읽고 검증한다.

작업:

- 샘플 `data/portfolio.csv` 작성
- 포트폴리오 행 모델 작성
- CSV 필수 컬럼 정의
- 비중 합계, 빈 값, 음수, 중복 티커 검증
- `stockrisk portfolio summary` 구현

검증:

- 정상 CSV 테스트
- 컬럼 누락 테스트
- 비중 합계 이상 테스트
- 중복 티커 테스트
- CLI summary 스모크 테스트

완료 기준:

- 잘못된 CSV는 명확한 오류 메시지를 낸다.
- 정상 CSV는 종목별 비중 요약을 출력한다.

## Milestone 2: Portfolio Concentration Risk

목표: 종목/섹터/테마 집중 위험을 계산한다.

작업:

- 섹터/테마 컬럼 처리
- 종목 집중도 계산
- 섹터 집중도 계산
- 테마 집중도 계산
- 초보자용 경고 문장 생성

검증:

- 단일 종목 과집중 테스트
- 섹터/테마 과집중 테스트
- 분산 포트폴리오 낮은 위험 테스트
- 경계값 테스트

완료 기준:

- 집중 위험 점수가 0~100 범위로 나온다.
- 점수 이유가 사람이 읽을 수 있게 설명된다.

## Milestone 3: Fixture-Based Events and Market Snapshot

목표: 외부 API 없이 이벤트/시장 위험 흐름을 먼저 완성한다.

작업:

- `data/fixtures/events_week.json`
- `data/fixtures/market_snapshot.json`
- 이벤트 위험 계산
- 시장 위험 계산
- `stockrisk events week`
- `stockrisk macro snapshot`

검증:

- CPI/FOMC 이벤트 위험 테스트
- VIX/금리/환율/지수 위험 테스트
- 데이터 누락 처리 테스트
- CLI 스모크 테스트

완료 기준:

- fixture만으로 이번 주 이벤트와 시장 스냅샷이 출력된다.
- 누락된 지표는 부족한 데이터로 표시된다.

## Milestone 4: Risk Score Aggregation

목표: 위험 요소를 합산해 전체 위험도와 등급을 만든다.

작업:

- 위험 점수 가중치 정의
- 위험 등급 계산
- 핵심 이유 정렬
- 영향 가능 종목 연결

검증:

- 점수 범위 테스트
- 등급 경계값 테스트
- 핵심 이유 우선순위 테스트
- 빈 데이터 fallback 테스트

완료 기준:

- 전체 위험 점수와 등급이 항상 결정된다.
- 이유와 부족한 데이터가 함께 반환된다.

## Milestone 5: Daily Report

목표: 초보자용 `reports/daily_report.md`를 생성한다.

작업:

- Markdown 리포트 템플릿
- 필수 섹션 생성
- 초보자 경보 `관찰/주의/경계` 요약
- 사실/해석/추정/모름 구분
- 가격/환율과 지정 예산 기준 가능 수량 섹션
- 매수/매도 추천 금지 문구 검사
- `stockrisk report daily`
- `stockrisk context today`

검증:

- 리포트 생성 테스트
- 필수 섹션 검사
- 금지 문구 검사
- 샘플 포트폴리오 end-to-end 테스트

완료 기준:

- `reports/daily_report.md`가 생성된다.
- 초보자용 설명이 포트폴리오와 연결된다.
- 직접 투자 지시 문구가 없다.

## Milestone 6: Runtime Diagnostics

목표: 문제가 생기면 사용자가 코드 대신 로그와 검증 리포트만 보면 되게 만든다.

작업:

- `run_id` 생성
- `logs/stockrisk.log`
- `logs/stockrisk-events.jsonl`
- 단계별 이벤트 기록
- 예외 요약 기록
- `reports/verification_report.md` 자동 생성

검증:

- CLI 실행 시 로그 생성 테스트
- JSONL 이벤트 파싱 테스트
- 실패 케이스 로그 테스트
- 검증 리포트 생성 테스트

완료 기준:

- 실패 원인이 로그와 검증 리포트에 남는다.
- JSONL 이벤트는 줄 단위 JSON으로 파싱 가능하다.

## Milestone 7: External Data Collectors

목표: 실제 무료 데이터 소스를 하나씩 연결한다.

세부 개발 순서와 검증 기준은 `COLLECTOR_ROADMAP.md`를 따른다.

작업 순서:

1. SQLite 캐시와 collector 공통 결과 형식
2. OpenDART
3. SEC EDGAR
4. FRED
5. Fed/BLS/BEA 공식 일정
6. FinanceDataReader 또는 대체 일별 가격 데이터
7. pykrx
8. Alpha Vantage는 이벤트성 보조 호출만 검토
9. OpenBB/MCP는 수집 백엔드가 안정된 뒤 대화형 분석 레이어로 검토
10. 뉴스 데이터는 마지막에 검토

판단 기준:

- 공식 원천을 우선한다.
- 스크래핑/래퍼 계층은 생산성 도구로 쓰되 중요한 숫자는 교차검증한다.
- 무료 API 한도 때문에 모든 외부 응답은 SQLite 또는 파일 캐시에 저장한다.
- 외부 수집 실패는 리포트 실패가 아니라 `부족한 데이터`로 표시한다.

검증:

- 네트워크 없는 fixture 테스트
- 네트워크 있는 통합 테스트
- API 실패 fallback 테스트
- 원본 응답 캐시 확인

완료 기준:

- 외부 API 실패가 전체 리포트 실패로 번지지 않는다.
- 데이터 출처와 갱신 시점이 리포트에 표시된다.

## Milestone 8: Codex Skill

목표: Codex가 이 도구의 결과를 바탕으로 일관된 위험 설명을 하게 만든다.

작업:

- `skills/stock-risk-analyst/SKILL.md`
- 사용 규칙, 금지 규칙, 출력 형식 작성
- `stockrisk context today`와 연결

검증:

- Skill 문서 필수 규칙 검사
- context 출력 포맷 검사

완료 기준:

- Codex가 보고서와 컨텍스트를 읽고 같은 기준으로 설명할 수 있다.

## Milestone 9: MCP Later

목표: 개인용 로컬 도구가 안정화된 뒤 MCP 서버를 붙인다.

후보 도구:

- `get_portfolio`
- `get_portfolio_risk`
- `get_market_snapshot`
- `get_event_calendar`
- `get_filings`
- `get_macro_indicators`
- `generate_daily_report`
- `explain_risk_for_beginner`

MCP는 MVP 완료 전에는 시작하지 않는다.

## Milestone 10: Data Intelligence Foundation

목표: 공개/오픈소스 데이터 소스를 넓게 붙일 수 있도록 데이터 허브 기반을 만든다.

작업:

- daily report 근거 데이터를 `Data Quality Score`로 점수화
- `stockrisk data health` CLI 제공
- context JSON에 waterfall, exposure, data quality, timeline 차트용 payload 제공
- Source Registry와 Raw/Normalized/Signal/Visual 레이어 규칙 문서화

검증:

- fixture만으로 데이터 신뢰도 점수 계산
- fallback, partial, failed, not_collected 상태별 점수 테스트
- `stockrisk context today`에 시각화 payload 포함
- daily report에 데이터 신뢰도 섹션 포함

완료 기준:

- 리포트 사용자는 위험 점수와 데이터 신뢰도를 별도로 확인할 수 있다.
- 다음 dashboard 개발이 같은 context JSON을 재사용할 수 있다.

## Milestone 11: Visual Risk Dashboard V1

목표: Markdown을 읽기 전에 중요한 위험을 한 화면에서 파악하게 만든다.

작업:

- Plotly 기반 self-contained HTML dashboard 구현
- 위험 점수 카드, 데이터 신뢰도 카드, risk waterfall, portfolio treemap, event timeline, ETF 숨은 노출 chart 제공
- daily context JSON을 화면 입력으로 사용

검증:

- 네트워크 없이 dashboard fixture 실행
- 차트 수치가 daily report/context와 일치
- 브라우저 렌더링에서 주요 차트가 비어 있지 않음

## Milestone 12: ETF and Hidden Exposure Analysis

목표: 직접 보유와 ETF 내부 보유가 겹쳐 실제 노출이 커지는 위험을 찾는다.

작업:

- ETF 구성 데이터 수집 후보 검토
- 보유 종목/ETF 구성 종목 매핑
- 실질 상위 노출 종목, 섹터, 테마 계산
- 중복 노출 경보와 차트 payload 생성

검증:

- fixture ETF holdings로 NVDA/반도체 중복 노출 계산
- 직접 보유와 ETF 간 중복이 없는 경우 낮은 위험 표시
- 데이터 부족 시 ETF 내부 보유 미확인으로 표시

## Milestone 13: Alert Automation

목표: 리포트를 열지 않아도 중요한 위험 변화만 알림으로 받는다.

작업:

- 위험 점수 급등, 데이터 신뢰도 급락, 공시 발생, 주요 일정 D-1, 가격 급변 알림 규칙
- Windows notification 또는 파일 기반 알림부터 시작
- 이후 Telegram/Discord/Email 후보 검토

검증:

- fixture 조건별 알림 생성
- 중복 알림 제거
- 알림 문구에 매수/매도 지시가 없음을 검사
