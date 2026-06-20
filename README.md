# Stock Risk Copilot

개인 포트폴리오의 위험 신호를 수집, 계산, 설명, 시각화하는 로컬 주식 리스크 브리핑 도구입니다.

이 프로젝트는 투자 지시나 매수/매도 추천을 자동으로 내리는 도구가 아닙니다. 보유 종목, 시장 지표, 일정, 공시, 가격, ETF 내부 구성 같은 공개/fixture 데이터를 모아 “오늘 무엇을 확인해야 하는지”를 초보자도 읽기 쉬운 리포트와 대시보드로 정리하는 것이 목적입니다.

핵심 방향은 다음과 같습니다.

```text
넓게 수집한다
-> 근거 품질을 점수화한다
-> 내 포트폴리오와 연결되는 위험 신호만 고른다
-> Markdown 리포트, HTML 대시보드, 알림 파일로 보여준다
```

## 현재 완료 상태

- 개인용 MVP 개발 완료
- 데이터 신뢰도, 시각화 대시보드, ETF 숨은 노출, 파일 기반 알림 고도화 완료
- `scripts/verify.ps1` 전체 검증 PASS
- 테스트 `52 passed`
- 커버리지 `89%`
- 정적 검사 `ruff`, `mypy` 통과
- CLI smoke test, 리포트 정책 검사, 로그 진단 검사 통과
- Chrome headless 렌더링 기준 `reports/dashboard.html`의 Plotly graph 5개 생성 확인

최종 검증 결과는 아래 파일에서 확인할 수 있습니다.

```text
reports/verification_report.md
```

## 새 컴퓨터 / Codex 온보딩

다른 컴퓨터에서 Codex가 이 프로젝트를 처음 연결하면 먼저 아래 문서를 읽습니다.

```text
CODEX_ONBOARDING.md
```

최소 실행 순서:

```powershell
cd <repo-root>
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\stockrisk.exe sources status
.\scripts\verify.ps1
```

실제 포트폴리오와 투자 메모는 git에 넣지 않고 `data/private/`에 둡니다. 새 컴퓨터에서는 이 폴더의 개인 파일을 별도로 복사해야 합니다.

## 이번 고도화에서 달라진 점

### 1. 텍스트 리포트 중심에서 시각화 대시보드까지 확장

이전에는 `reports/daily_report.md`를 읽어야 위험 신호를 파악할 수 있었습니다. 이제는 아래 명령으로 HTML 대시보드를 생성해 위험 점수, 데이터 신뢰도, 포트폴리오 노출, 이벤트 일정을 차트로 확인할 수 있습니다.

```powershell
stockrisk dashboard build
```

생성 파일:

```text
reports/dashboard.html
```

### 2. 리포트의 “근거 품질”을 별도 점수로 표시

위험 점수와 데이터 신뢰도를 분리했습니다. 그래서 리포트가 위험하다고 말할 때, 그 판단의 근거가 충분한지까지 함께 볼 수 있습니다.

```powershell
stockrisk data health
```

예를 들어 가격 데이터가 fixture이고, SEC 공시 live가 미실행이며, 뉴스 데이터가 없으면 데이터 신뢰도에서 그 약점이 따로 표시됩니다.

### 3. ETF 내부 구성으로 숨은 노출을 계산

직접 보유 종목과 ETF 내부 구성 종목이 겹치는 경우, 겉보기보다 특정 종목이나 섹터 노출이 커질 수 있습니다. 이를 계산하는 기반을 추가했습니다.

```powershell
stockrisk etf exposure
```

현재는 `data/fixtures/etf_holdings.json`에 있는 ETF를 기준으로 분석합니다. 보유 ETF가 없으면 해당 없음으로 표시합니다.

### 4. 알림용 Markdown 파일 생성

daily report를 다 읽지 않아도 중요한 경보만 따로 확인할 수 있도록 알림 리포트를 분리했습니다.

```powershell
stockrisk alerts daily
```

생성 파일:

```text
reports/alerts.md
```

### 5. Codex와 대시보드가 같은 JSON context를 재사용

`stockrisk context today` 출력에 `data_quality`, `visuals`, `etf_exposure`가 추가되었습니다. 앞으로 웹 UI, MCP, 자동 알림을 붙여도 같은 계산 결과를 재사용할 수 있습니다.

## 현재 동작 흐름

```text
data/portfolio.csv 또는 data/private/portfolio.csv
  -> 포트폴리오 검증
  -> 가격/환율, 시장 지표, 일정, 공시, ETF fixture 수집
  -> 위험 점수 계산
  -> 데이터 신뢰도 계산
  -> 초보자 경보 생성
  -> daily_report.md / dashboard.html / alerts.md / context JSON 생성
```

## 추가된 도구

### 1. Stock Risk CLI

프로젝트의 핵심 실행 도구입니다. `stockrisk` 명령으로 포트폴리오 요약, 시장 이벤트, 공시, 가격, 리포트 생성을 실행합니다.

새 PowerShell에서 `stockrisk` 명령을 바로 못 찾으면 아래처럼 프로젝트 가상환경 실행 파일을 직접 호출합니다.

```powershell
.\.venv\Scripts\stockrisk.exe sources status
```

주요 명령:

```powershell
stockrisk portfolio summary
stockrisk events week
stockrisk events official --fixture --today 2026-06-13
stockrisk macro snapshot
stockrisk macro fred --fixture
stockrisk prices snapshot --fixture --budget-krw 1000000
stockrisk filings sec --fixture
stockrisk filings dart --fixture
stockrisk report daily
stockrisk context today
stockrisk sources status
stockrisk data health
stockrisk dashboard build
stockrisk alerts daily
stockrisk etf exposure
```

### 2. 일일 위험 리포트 생성 도구

`stockrisk report daily` 명령으로 초보자용 Markdown 리포트를 생성합니다.

생성 위치:

```text
reports/daily_report.md
```

리포트에 포함되는 내용:

- 오늘 포트폴리오 위험도
- 데이터 신뢰도
- 초보자 경보 `관찰/주의/경계`
- 핵심 위험 이유
- 영향을 받을 수 있는 보유 종목
- ETF 숨은 노출
- 가격과 지정 예산 기준 가능 수량
- 초보자용 설명
- 사실 / 해석 / 추정 / 모르는 것 구분
- 오늘 확인할 것
- 부족한 데이터
- 수집 실패 알림과 근거 데이터

### 3. 포트폴리오 집중 위험 계산 도구

`data/private/portfolio.csv` 또는 `data/portfolio.csv`를 읽어서 종목, 섹터, 테마 집중도를 계산합니다. CSV는 기존 `weight` 비중표 형식과 `quantity`, `average_price`, `current_price`, `fx_rate_krw`를 가진 수량 기반 아이템 형식을 모두 지원합니다. 비상장/수동 가격 자산은 `market=PRIVATE`, `price_source=manual`, `liquidity=private`로 기록합니다.

확인 명령:

```powershell
stockrisk portfolio summary
```

현재 합성 샘플 기준으로는 섹터/테마 집중 위험을 계산할 수 있습니다.

### 4. 가격 스냅샷과 지정 예산 계산 도구

가격 fixture 또는 FinanceDataReader live 가격과 환율을 사용해서 지정한 예산으로 실제 몇 주를 살 수 있는지 정수 주식 단위로 계산합니다.

확인 명령:

```powershell
stockrisk prices snapshot --fixture --budget-krw 1000000
stockrisk prices snapshot --live --budget-krw 1000000
```

예시 출력 개념:

- 엔비디아: 3주 가능
- 아마존: 2주 가능
- QQQ: 1주 가격이 지정 예산을 넘으면 0주 가능

이 기능은 “예산을 여러 종목에 균등 분할”처럼 현실적으로 체결할 수 없는 계산을 피하기 위해 추가했습니다.

### 5. 초보자 경보 규칙 도구

리포트에 `관찰/주의/경계` 경보를 3개 이내로 요약합니다.

현재 반영된 경보 기준:

- 포트폴리오 집중도
- 3일 이내 중요 경제 일정
- 시장 스트레스 신호
- 환율 변동
- 신규 공시

예시:

```text
경계 | 포트폴리오 집중도가 높습니다
주의 | 미국 CPI 발표 일정이 가깝습니다
주의 | 시장 스트레스 신호가 겹쳤습니다
```

### 6. 공시 수집 도구

보유 종목 관련 공시를 확인하는 수집기를 추가했습니다.

미국 공시:

```powershell
stockrisk filings sec --fixture
```

국내 공시:

```powershell
stockrisk filings dart --fixture
```

fixture 기반 검증과 OpenDART live 호출은 완료되어 있습니다. SEC EDGAR live 호출은 User-Agent가 설정되어 있지만 현재 네트워크에서 `HTTP 403 Forbidden`이 반환되어, 수집 실패 이유를 표시한 뒤 fixture fallback으로 리포트가 계속 동작하게 처리했습니다.

필요 환경변수:

```text
STOCKRISK_SEC_USER_AGENT
OPENDART_API_KEY
```

### 7. FRED 거시 지표 수집 도구

금리, CPI, 실업률 등 거시 지표를 수집하고 시장 위험 계산에 활용하는 도구입니다.

확인 명령:

```powershell
stockrisk macro fred --fixture
```

실제 live 호출에는 FRED API key가 필요합니다.

```text
FRED_API_KEY
```

### 8. 공식 일정 수집 도구

FOMC, CPI, GDP 같은 주요 일정을 7일 horizon으로 필터링합니다.

확인 명령:

```powershell
stockrisk events official --fixture --today 2026-06-13
```

### 9. 데이터 소스 상태 진단 도구

현재 어떤 외부 데이터 소스를 사용할 수 있고, 어떤 키나 패키지가 부족한지 확인합니다.

확인 명령:

```powershell
stockrisk sources status
```

진단 대상:

- OpenDART
- SEC EDGAR
- FRED
- FinanceDataReader
- pykrx
- Alpha Vantage

### 9-1. 데이터 신뢰도 진단 도구

daily report와 같은 근거 데이터를 기준으로 오늘 리포트의 데이터 신뢰도를 점수화합니다.

확인 명령:

```powershell
stockrisk data health
```

출력 개념:

- 전체 데이터 신뢰도 점수
- 가격/환율, 시장 지표, 이벤트, 공시, 뉴스 수집 상태
- fallback, 부분 수집, 미수집 근거
- 대시보드 차트가 사용할 context JSON의 품질 확인

### 9-2. 시각화 대시보드

Markdown을 읽기 전에 위험 점수와 데이터 신뢰도를 한 화면에서 볼 수 있는 self-contained HTML 대시보드를 생성합니다.

```powershell
stockrisk dashboard build
```

생성 위치:

```text
reports/dashboard.html
```

포함 화면:

- 전체 위험도와 데이터 신뢰도 카드
- 위험 점수 분해 bar chart
- 포트폴리오 노출 treemap
- 데이터 신뢰도 bar chart
- 이벤트 timeline
- ETF 숨은 노출 chart
- 상위 위험 근거 목록

### 9-3. ETF 숨은 노출 분석

ETF 내부 구성 종목을 보유 비중에 반영해 직접 보유와 겹치는 실질 노출을 계산합니다.

```powershell
stockrisk etf exposure
```

현재는 `data/fixtures/etf_holdings.json` fixture registry에 있는 ETF만 분석합니다. ETF가 없거나 registry에 없으면 해당 없음으로 표시합니다.

### 9-4. 파일 기반 알림 리포트

초보자 경보, 데이터 품질 경보, 상위 위험 근거를 알림용 Markdown으로 따로 생성합니다.

```powershell
stockrisk alerts daily
```

생성 위치:

```text
reports/alerts.md
```

### 10. 검증 자동화 도구

사용자가 코드 하나하나를 확인하지 않아도 되도록 전체 검증 스크립트를 추가했습니다.

실행 명령:

```powershell
.\scripts\verify.ps1
```

검증 항목:

- 패키지 설치
- 포맷 검사
- 린트 검사
- 타입 검사
- 테스트와 커버리지
- CLI smoke test
- 리포트 금지 문구 검사
- 로그/진단 파일 검사

### 11. 런타임 로그와 디버깅 도구

문제가 생겼을 때 어디서 실패했는지 추적할 수 있도록 로그와 검증 리포트를 생성합니다.

주요 파일:

```text
logs/stockrisk.log
logs/stockrisk-events.jsonl
reports/verification_report.md
```

확인 순서:

1. `reports/verification_report.md`
2. `logs/stockrisk.log`
3. `logs/stockrisk-events.jsonl`
4. 실패한 CLI 명령 재실행
5. 관련 단위 테스트 재실행

### 12. Codex 주식 스킬

Codex에서 `주식 스킬` 또는 `$stock-skill`이라고 명시했을 때만 동작하는 전용 Skill을 추가했습니다.

위치:

```text
<codex-home>/skills/stock-skill
skills/stock-skill
```

역할:

- 이 프로젝트를 기준으로 포트폴리오와 리포트를 읽음
- 한국어 기업명과 ETF명을 우선 사용
- 영어 티커는 보조 표기로 사용
- 명시적으로 `주식 스킬`이라고 부를 때만 동작

## 주요 폴더

```text
data/private/       개인 포트폴리오와 투자자 프로필
data/inbox/         사용자가 제공한 이미지, CSV, 텍스트 원본
data/history/       날짜별 데이터 스냅샷
data/fixtures/      네트워크 없이 검증 가능한 샘플 데이터
reports/            생성 리포트와 검증 리포트
logs/               실행 로그와 JSONL 이벤트 로그
src/stockrisk/      실제 프로그램 코드
tests/              자동 테스트
scripts/            검증 스크립트
skills/             프로젝트용 Skill 정의
```

## 가장 많이 쓰는 명령

전체 검증:

```powershell
.\scripts\verify.ps1
```

일일 리포트 생성:

```powershell
stockrisk report daily
```

Codex가 읽기 좋은 JSON context 생성:

```powershell
stockrisk context today
```

지정 예산 기준 가능 수량 확인:

```powershell
stockrisk prices snapshot --fixture --budget-krw 1000000
stockrisk prices snapshot --live --budget-krw 1000000
```

데이터 소스 상태 확인:

```powershell
stockrisk sources status
```

## 아직 남은 확장 작업

개인용 MVP와 1차 고도화는 완료되었지만, 아래 항목은 다음 고도화 단계입니다.

- daily report와 Codex context가 fixture 대신 live 데이터를 자동 선택하도록 통합
- OpenDART 공시 중요도 필터링과 중복성 낮추기
- SEC EDGAR `HTTP 403 Forbidden` 원인 확인 또는 대체 접근 경로 검토
- ETF holdings의 live/public source 연동
- Windows notification, Telegram, Discord 같은 실제 알림 채널 연결
- 실제 최신 데이터 기반 위험 근거 강화
- OpenBB 같은 전문 분석 도구 연동 검토
- MCP 서버화
- 대시보드 UX 고도화와 모바일 화면 최적화

## 실제 데이터 수집 키 준비

실제 live 데이터 수집을 켜려면 아래 문서를 기준으로 키를 준비합니다.

```text
SECRETS_SETUP.md
```

현재 필요한 값은 `FRED_API_KEY`, `OPENDART_API_KEY`, `STOCKRISK_SEC_USER_AGENT`입니다. FRED와 OpenDART는 live 검증이 완료되었습니다. SEC EDGAR는 API key가 아니라 요청자 식별용 User-Agent를 사용하며, 현재 환경에서는 403이므로 fallback으로 처리됩니다.

현재 기준으로는 “네트워크 없이 재현 가능한 개인용 위험 감지 리포트/대시보드/알림 도구”와 “FRED/OpenDART/가격 live 수집을 수동 실행할 수 있는 도구”가 완성된 상태입니다.
