# Collector Roadmap

- 작성일: 2026-06-13
- 목적: 외부 데이터 수집기를 어떤 순서로 개발하고 어떻게 검증할지 고정
- 기준 문서: `TOOLING_REVIEW.md`, `DATA_SOURCES.md`, `IMPLEMENTATION_PLAN.md`

## Current Status

이미 완료된 기반:

- SQLite 캐시: `data/cache/stockrisk.sqlite3`
- 소스 상태 진단 CLI: `stockrisk sources status`
- 키 없음/패키지 없음 상태를 실패가 아니라 진단 결과로 표시
- 전체 검증: `scripts/verify.ps1`

## Development Order

| Order | Feature | Why First | Required Secret |
| ---: | --- | --- | --- |
| 1 | Collector contract hardening | 모든 수집기가 같은 실패/캐시 형식을 쓰게 함 | None |
| 2 | SEC EDGAR collector | API key 없이 가능, 미국 보유 종목에 즉시 유용 | `STOCKRISK_SEC_USER_AGENT` |
| 3 | FRED collector | 시장 위험 설명의 핵심 | `FRED_API_KEY` |
| 4 | Official calendar collector | FOMC/CPI/GDP 일정 위험 감지 | None |
| 5 | OpenDART collector | 국내 보유 종목 공시 감지 | `OPENDART_API_KEY` |
| 6 | Price snapshot collector | 현재가, 지수, 환율, VIX 보강 | Optional package |
| 7 | Report integration | 수집 결과를 daily report에 반영 | None |
| 8 | Beginner alert rules | 관찰/주의/경계 3단계 문장 생성 | None |
| 9 | OpenBB/MCP adapter | 대화형 분석 레이어 | Later |

## Slice 1: Collector Contract Hardening

목표:

모든 수집 결과가 동일한 구조로 저장되고 리포트에 연결될 수 있게 한다.

작업:

- `CollectorResult` 모델 확정
- `SourceStatus` 모델 확정
- SQLite raw response schema 확정
- cache hit/miss 기록
- `source`, `cache_key`, `fetched_at`, `data_timestamp`, `status`, `fallback`, `missing_reason` 필드 보장

검증:

- SQLite 저장/조회 테스트
- 같은 key 재저장 테스트
- missing-key 상태 테스트
- `stockrisk sources status` CLI 스모크

현재 상태:

`Done`. `scripts/verify.ps1` PASS.

## Slice 2: SEC EDGAR Collector

목표:

보유 미국 종목의 최신 SEC filing을 확인한다.

계약:

| Item | Decision |
| --- | --- |
| Input | portfolio holdings where `market == US` |
| Required env | `STOCKRISK_SEC_USER_AGENT` |
| API | `https://data.sec.gov/submissions/CIK##########.json` |
| Cache key | `sec:submissions:{cik}` |
| Output | recent filing list with accession number, form type, filing date |
| Missing mode | User-Agent 없음, CIK 없음, network 실패 |

작업:

- ticker -> CIK mapping fixture 작성
- SEC submissions fixture 작성
- collector 구현
- rate limit guard 또는 요청 간격 정책 추가
- SQLite 캐시 저장
- `stockrisk filings sec` 또는 `stockrisk sources sec` CLI 검토
- daily context의 filings missing_data를 실제 결과로 대체

검증:

- User-Agent 없으면 exit code 0, missing_data 표시
- fixture로 10-K/10-Q/8-K 파싱
- 같은 accession number 중복 제거
- 깨진 JSON이면 missing_data 처리
- live 통합은 환경변수가 있을 때만 수동 실행

완료 기준:

- 네트워크 없이 fixture 테스트 통과
- `scripts/verify.ps1` 통과
- 리포트에 `보유 종목 최신 공시`가 실제 SEC 결과 또는 명확한 부족 데이터로 표시

현재 상태:

`Done`. Fixture parser, SEC CLI, filing risk scoring, daily context missing-data integration, and verification coverage are in place. Live mode remains opt-in through `STOCKRISK_SEC_USER_AGENT`; the current network returns `HTTP 403 Forbidden`, so the collector reports ticker-level failure reasons and falls back to fixture data.

## Slice 3: FRED Collector

목표:

금리, CPI, 실업률 등 거시 지표를 수집해 시장 위험 판단에 사용한다.

계약:

| Item | Decision |
| --- | --- |
| Input | configured FRED series IDs |
| Required env | `FRED_API_KEY` |
| Cache key | `fred:{series_id}:{start}:{end}` |
| Output | normalized time series observations |
| Missing mode | key 없음, 429, 빈 관측치, JSON 오류 |

초기 series 후보:

- 미국 10년물 금리
- 연방기금금리 또는 정책금리
- CPI
- 실업률
- 달러 인덱스 또는 환율 후보는 별도 검토

검증:

- key 없음 테스트
- fixture observations 파싱 테스트
- 오래된 데이터는 `stale`로 표시
- 시장 스냅샷에 데이터 시각 표시

현재 상태:

`Done`. Fixture parser, FRED macro CLI, market risk conversion, missing-key/live opt-in handling, Windows user-env fallback, live verification, and test coverage are in place.

## Slice 4: Official Calendar Collector

목표:

오늘/내일/7일 이내 주요 일정 위험을 자동 생성한다.

대상:

- FOMC calendar
- BLS CPI schedule
- BEA GDP/personal income schedule

검증:

- fixture HTML/JSON 파싱
- 오늘 기준 7일 이내 필터
- `관찰` 레벨 일정 생성
- 파싱 실패 시 기존 fixture fallback

현재 상태:

`Done`. JSON fixture parser, 7일 horizon filter, `stockrisk events official --fixture`, and verification coverage are in place.

## Slice 5: OpenDART Collector

목표:

국내 보유 종목의 신규 공시를 확인한다.

계약:

| Item | Decision |
| --- | --- |
| Input | portfolio holdings where `market == KR` |
| Required env | `OPENDART_API_KEY` |
| First cache | `corpCode.xml` daily |
| Cache key | `dart:list:{corp_code}:{date_range}` |
| Dedup key | `rcept_no` |
| Missing mode | key 없음, corp_code 없음, limit 초과, XML/JSON 오류 |

검증:

- key 없음 테스트
- corpCode fixture 파싱
- 공시 목록 fixture 파싱
- rcept_no 중복 제거
- 요청 제한 오류는 `데이터 부족`으로 처리

현재 상태:

`Done`. corpCode XML fixture parser, OpenDART filings fixture parser, `stockrisk filings dart --fixture`, missing-key/live opt-in handling, 365-day live lookup, OpenDART no-data handling, live verification, and test coverage are in place.

## Slice 6: Price Snapshot Collector

목표:

가격, 지수, 환율, VIX를 fixture 대신 실제 일별 데이터로 보강한다.

후보:

- FinanceDataReader
- pykrx
- 공식/대체 source fallback

검증:

- 패키지 미설치 시 `not_installed`
- fixture fallback
- 가격 timestamp 표시
- 중요한 가격은 source 이름을 리포트에 표시

현재 상태:

`Done`. `stockrisk prices snapshot --fixture --budget-krw 1000000` CLI, 가격 fixture, 환율 기반 정수 주식 예산 계산, FinanceDataReader/pykrx live 가격 수집, 단위 테스트와 전체 검증이 완료되어 있다. `stockrisk prices snapshot --live --budget-krw 1000000`로 실제 가격 기준 정수 주식 가능 수량을 확인할 수 있다.

## Slice 7: Report Integration

목표:

수집 결과가 daily report에 자연스럽게 들어가게 한다.

추가 섹션 후보:

- 데이터 출처와 갱신 시각
- 오늘/내일 일정
- 신규 공시
- 시장 스트레스 신호
- 부족한 데이터와 이유

검증:

- 필수 섹션 유지
- 매수/매도 지시 금지 유지
- source metadata가 context JSON에 포함
- beginner explanation이 실제 source 결과를 참조

현재 상태:

`Done`. Daily context에 `prices`와 `budget_options`가 포함되고, daily report에 `가격과 지정 예산 기준 가능 수량` 섹션이 추가되었다. `scripts/verify.ps1` 기준 필수 섹션/금지 문구/CLI smoke 검증을 통과한다.

## Slice 8: Beginner Alert Rules

목표:

초보자가 숫자보다 먼저 볼 수 있는 3단계 경보를 만든다.

레벨:

| Level | Meaning |
| --- | --- |
| 관찰 | 곧 이벤트가 있으니 확인 |
| 주의 | 변동성 확대 가능성 |
| 경계 | 여러 위험 신호가 동시에 발생 |

초기 규칙:

- VIX 상승
- 미국 10년물 금리 급등
- USD/KRW 급등
- CPI/FOMC/GDP 전날
- 보유 종목 신규 주요 filing
- guidance 하향 또는 희석 이벤트

검증:

- 규칙별 fixture 테스트
- 중복 경보 제거
- 리포트에는 행동 문장 3개 이내로 요약

현재 상태:

`Done`. Portfolio concentration, 3일 이내 high importance 일정, 시장 스트레스, 환율 변동, 신규 공시를 `관찰/주의/경계` 경보로 압축한다. Daily report의 `초보자 경보` 섹션과 `context today`의 `alerts` 필드에 3개 이내로 노출된다.

## Live Test Policy

기본 검증은 네트워크 없이 통과해야 한다.

Live test는 아래 조건일 때만 실행한다.

- 사용자가 키 또는 User-Agent를 제공했다.
- 호출량이 작고 캐시가 켜져 있다.
- 실패해도 전체 검증이 실패하지 않는다.

Live test 결과는 `reports/verification_report.md` 또는 별도 daily report에 출처와 시각을 남긴다.
