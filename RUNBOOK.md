# Stock Risk Copilot Runbook

## Common Commands

새 컴퓨터 또는 새 Codex 세션에서 처음 시작할 때는 먼저 `CODEX_ONBOARDING.md`를 확인한다.

최소 부트스트랩:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\stockrisk.exe sources status
.\scripts\verify.ps1
```

개발 중 전체 검증:

```powershell
.\scripts\verify.ps1
```

새 PowerShell에서 `stockrisk` 명령을 못 찾으면 가상환경 실행 파일을 직접 호출한다.

```powershell
.\.venv\Scripts\stockrisk.exe sources status
```

포트폴리오 요약:

```powershell
stockrisk portfolio summary
```

이번 주 이벤트:

```powershell
stockrisk events week
```

공식 일정 fixture 확인:

```powershell
stockrisk events official --fixture --today 2026-06-13
```

매크로 스냅샷:

```powershell
stockrisk macro snapshot
```

FRED fixture 기반 매크로 확인:

```powershell
stockrisk macro fred --fixture
```

가격 fixture와 지정 예산 기준 가능 수량 확인:

```powershell
stockrisk prices snapshot --fixture --budget-krw 1000000
```

실제 가격과 지정 예산 기준 가능 수량 확인:

```powershell
stockrisk prices snapshot --live --budget-krw 1000000
```

FRED live 확인은 API key 설정 후 명시적으로 실행한다.

```powershell
$env:FRED_API_KEY="your-fred-api-key"
stockrisk macro fred --live
```

일일 리포트 생성:

```powershell
stockrisk report daily
```

생성된 리포트에는 `초보자 경보`, `가격과 지정 예산 기준 가능 수량`, `부족한 데이터`가 함께 표시된다.

Codex용 컨텍스트 생성:

```powershell
stockrisk context today
```

데이터 신뢰도 확인:

```powershell
stockrisk data health
```

이 명령은 daily report와 같은 근거 데이터를 사용해 가격, 공시, 일정, 시장 지표, 뉴스 수집 상태를 점수화한다. 점수가 낮으면 투자 판단이 아니라 데이터 품질 한계로 먼저 해석한다.

로컬 시각화 대시보드 생성:

```powershell
stockrisk dashboard build
```

생성 위치:

```text
reports/dashboard.html
```

ETF 내부 구성 기반 숨은 노출 확인:

```powershell
stockrisk etf exposure
```

현재는 `data/fixtures/etf_holdings.json`에 있는 ETF만 분석한다. 보유 ETF가 fixture registry에 없으면 해당 없음으로 표시한다.

파일 기반 알림 리포트 생성:

```powershell
stockrisk alerts daily
```

생성 위치:

```text
reports/alerts.md
```

## Development Loop

개발은 아래 문서를 기준으로 진행한다.

```text
DEVELOPMENT_WORKFLOW.md
COLLECTOR_ROADMAP.md
```

기능을 완료했다고 말하려면 코드 구현만으로는 부족하다. `scripts/verify.ps1`가 통과하고, `PROJECT_STATUS.md`에 상태가 반영되어야 한다.

외부 데이터 소스/토큰 상태 확인:

```powershell
stockrisk sources status
```

SEC EDGAR fixture 기반 공시 확인:

```powershell
stockrisk filings sec --fixture
```

OpenDART fixture 기반 공시 확인:

```powershell
stockrisk filings dart --fixture
```

SEC EDGAR live 확인은 User-Agent 설정 후 명시적으로 실행한다.

```powershell
$env:STOCKRISK_SEC_USER_AGENT="StockRiskCopilot contact@example.com"
stockrisk filings sec --live
```

현재 환경에서 SEC가 `HTTP 403 Forbidden`을 반환하면 설정 실패가 아니라 SEC endpoint 접근 차단으로 본다. 이 경우 수집기는 실패 원인을 티커별로 표시하고 fixture fallback 결과를 보여준다.

OpenDART live 확인은 API key 설정 후 명시적으로 실행한다.

```powershell
$env:OPENDART_API_KEY="your-opendart-api-key"
stockrisk filings dart --live
```

## External Source Keys

개발은 API 키 없이도 시작할 수 있다. 키가 없으면 해당 수집기는 실패가 아니라 `부족한 데이터`로 처리한다.

| Source | Required now? | Environment Variable | Note |
| --- | --- | --- | --- |
| OpenDART | No | `OPENDART_API_KEY` | 한국 공시 수집을 켤 때 필요 |
| SEC EDGAR | No | `STOCKRISK_SEC_USER_AGENT` | API key는 없지만 요청 식별용 User-Agent 필요 |
| FRED | No | `FRED_API_KEY` | 거시 지표 수집을 켤 때 필요 |
| FinanceDataReader | No | 없음 | 미국 주식/ETF와 환율 live 가격 수집 |
| pykrx | No | 없음 | 한국 주식 가격 확장 |
| Alpha Vantage | No | `ALPHA_VANTAGE_API_KEY` | 무료 한도가 작아 보조 호출에만 사용 |

캐시 DB:

```text
data/cache/stockrisk.sqlite3
```

이 파일은 런타임 산출물이므로 git에 올리지 않는다.

## Stock Skill

Codex Skill은 프로젝트 안에 템플릿으로 포함되어 있으며, 새 컴퓨터에서는 Codex skill 디렉터리에 별도 설치하거나 복사한다.

```text
skills/stock-skill
```

사용자가 `주식 스킬` 또는 `$stock-skill`이라고 명시했을 때만 이 프로젝트를 자동 실행하는 규칙을 담는다.

## Personal Data Locations

실제 포트폴리오는 아래 파일을 우선 사용한다.

```text
data/private/portfolio.csv
```

투자 계획과 사용자 배경 정보는 아래 파일을 확인한다.

```text
data/private/investor_profile.md
```

캡처 기반 보유 정보 스냅샷은 아래 패턴으로 저장한다.

```text
data/private/portfolio_snapshot_*.md
```

해당 파일이 없으면 샘플 파일을 사용한다.

```text
data/portfolio.csv
```

사용자가 제공한 이미지, CSV, 텍스트 원본은 아래에 둔다.

```text
data/inbox/
```

## Debugging Order

문제가 발생하면 아래 순서로 확인한다.

1. `reports/verification_report.md`
2. `logs/stockrisk.log`
3. `logs/stockrisk-events.jsonl`
4. `data/cache/raw/`
5. 실패한 CLI 명령 재실행
6. 관련 단위 테스트만 재실행

## Common Failure Categories

| Category | Meaning | Expected Handling |
| --- | --- | --- |
| `portfolio_missing` | `data/portfolio.csv` 없음 | 명확한 오류 후 종료 |
| `portfolio_invalid` | CSV 형식 오류 | 잘못된 컬럼/행 표시 |
| `source_unavailable` | 외부 데이터 소스 실패 | 리포트의 부족한 데이터에 기록 |
| `report_policy_violation` | 금지 문구 포함 | 검증 실패 후 문구 수정 |
| `log_invalid` | JSONL 파싱 실패 | 로깅 포맷 수정 |
| `unexpected_error` | 분류되지 않은 오류 | stack trace와 run_id 기록 |

## Runtime Logs

사람이 읽는 로그:

```text
logs/stockrisk.log
```

구조화 이벤트:

```text
logs/stockrisk-events.jsonl
```

예상 이벤트 흐름:

```text
run_started
portfolio_load_started
portfolio_loaded
market_snapshot_loaded
events_loaded
risk_score_calculated
report_write_started
report_written
run_completed
```

실패 시 예:

```text
run_started
portfolio_load_started
portfolio_load_failed
run_failed
```

## User-Facing Completion Signal

사용자는 코드 diff 대신 아래 세 가지를 보면 된다.

- `PROJECT_STATUS.md`에서 마일스톤 상태 확인
- `reports/verification_report.md`에서 검증 통과 여부 확인
- `reports/daily_report.md`에서 실제 결과물 확인
## Collection Evidence

`stockrisk report daily` 결과에는 다음 섹션이 포함되어야 한다.

- `수집 실패 알림`: 수집 실패, 부분 수집, fallback 사용, 미수집 항목을 사용자에게 직접 표시한다.
- `근거 데이터`: 포트폴리오, 경제 일정, 시장 지표, 공시, 가격/환율, 뉴스 데이터의 기준시점, 항목 수, 근거 출처를 표시한다.

`stockrisk context today` JSON에는 같은 정보를 `collection_failures`와 `evidence` 필드로 제공한다.
