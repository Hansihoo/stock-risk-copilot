# Project Status

| Feature Name | Feature Description | Progress Status | Notes |
| --- | --- | --- | --- |
| Report collection evidence | daily report와 Codex JSON context에 수집 실패 알림과 근거 데이터 목록을 표시한다. | Done | `수집 실패 알림`, `근거 데이터` 섹션과 `collection_failures`, `evidence` JSON 필드 추가. `python -m pytest tests\test_report.py -q` PASS. |
| Project planning docs | 목표, 구조, 개발 단계, 검증 방식, 디버깅 정책을 문서화한다. | Done | `README.md`에 프로젝트 개요, 이번 고도화 변경점, 현재 동작 흐름을 최신 상태로 정리. `SPEC.md`, `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md`, `VERIFY.md`, `RUNBOOK.md`, `DATA_SOURCES.md`, `AGENTS.md` 작성. |
| Project foundation | Python 패키지, 테스트, 검증 스크립트, 기본 로그 구조를 만든다. | Done | `pyproject.toml`, `src/stockrisk`, `tests`, `scripts/verify.ps1` 구축. `scripts/verify.ps1` PASS. |
| Portfolio input | `data/portfolio.csv` 또는 `data/private/portfolio.csv`를 읽고 검증하며 요약 CLI를 제공한다. | Done | 기존 `weight` 비중표와 `quantity`/`average_price`/`current_price` 수량 기반 아이템 형식을 모두 지원. 비상장/수동 가격 자산도 샘플 구조로 검증 가능. `stockrisk portfolio summary` PASS. |
| Portfolio concentration risk | 종목/섹터/테마 집중 위험을 계산한다. | Done | 합성 샘플 포트폴리오 기준 섹터/테마 집중 위험 계산 및 설명 생성. 테스트 PASS. |
| Fixture market and events | 외부 API 없이 이벤트와 시장 스냅샷 위험을 계산한다. | Done | `events_week.json`, `market_snapshot.json` fixture 기반 CLI와 위험 계산 구현. |
| Risk score aggregation | 위험 요소를 합산해 전체 위험도와 등급을 만든다. | Done | 포트폴리오, 시장, 이벤트 기여도 합산. 현재 샘플 리포트 위험도는 `중간` 57.20점. |
| Daily report generation | 초보자용 `reports/daily_report.md`를 생성한다. | Done | 필수 섹션, 사실/해석/추정/모르는 것, 부족한 데이터, 금지 문구 검사 구현. |
| Runtime diagnostics | 로그, JSONL 이벤트, 검증 리포트로 문제를 추적한다. | Done | `logs/stockrisk.log`, `logs/stockrisk-events.jsonl`, `reports/verification_report.md` 생성 및 smoke check PASS. |
| Personal data folders | 실제 포트폴리오, 받은 파일, 히스토리를 코드와 분리해 관리한다. | Done | `data/private`, `data/inbox`, `data/history`, `reports/daily`, `reports/history` 생성. 개인 포트폴리오/투자 메모/스냅샷/민감 산출물은 git 제외. |
| External data collectors | FRED, OpenDART, SEC EDGAR, 가격 수집 등 무료 데이터 소스를 붙인다. | In progress | FRED, OpenDART, FinanceDataReader/pykrx 가격 live 수집은 동작 확인. SEC EDGAR는 현재 네트워크에서 403이므로 fixture fallback으로 안전 처리. |
| Collector foundation | 외부 데이터 수집 전 공통 상태 진단과 SQLite 캐시를 제공한다. | Done | `stockrisk sources status`, `data/cache/stockrisk.sqlite3`, 수집 소스 환경변수 진단 추가. API 키 없이도 개발 가능하며 없는 소스는 데이터 부족으로 처리. `scripts/verify.ps1` PASS, coverage 89%. |
| SEC EDGAR collector | 보유 미국 종목의 SEC filing fixture/live 수집과 위험 점수를 제공한다. | Done | `stockrisk filings sec --live`에서 403 원인을 티커별로 표시하고 fixture fallback으로 계속 동작. `scripts/verify.ps1` PASS, 46 tests, coverage 89%. |
| FRED collector | 금리, CPI, 실업률 등 FRED 거시 지표 fixture/live 수집과 시장 위험 변환을 제공한다. | Done | `stockrisk macro fred --live` 성공. Windows 사용자 환경변수 fallback으로 Codex 재시작 없이 key 인식. `scripts/verify.ps1` PASS, 46 tests, coverage 89%. |
| Official calendar collector | FOMC/CPI/GDP 같은 공식 일정 fixture/later live 수집과 7일 horizon 필터를 제공한다. | Done | `stockrisk events official --fixture --today 2026-06-13`, 공식 일정 fixture, 7일 이내 이벤트 필터 추가. `scripts/verify.ps1` PASS, 46 tests, coverage 89%. |
| OpenDART collector | 국내 보유 종목의 OpenDART 공시 fixture/live 수집과 위험 점수를 제공한다. | Done | `stockrisk filings dart --live` 성공. 최근 1년 범위 조회와 오류 013 no-data 처리를 추가. `scripts/verify.ps1` PASS, 46 tests, coverage 89%. |
| Price snapshot collector | 가격, 지수, 환율, VIX fixture/live 수집과 월 예산 계산 기반을 제공한다. | Done | FinanceDataReader/pykrx live 가격 수집 추가. `stockrisk prices snapshot --live --budget-krw 1000000` 성공. `scripts/verify.ps1` PASS, 46 tests, coverage 89%. |
| Report integration | 수집된 가격과 예산 계산 결과를 daily report와 Codex용 JSON context에 반영한다. | Done | `reports/daily_report.md`에 지정 예산 기준 가능 수량 섹션 추가. `context today`에 `prices`, `budget_options` 포함. 현재 자동 리포트는 fixture 우선이며 live 자동 선택은 다음 고도화. `scripts/verify.ps1` PASS, 46 tests, coverage 89%. |
| Beginner alert rules | 초보자가 먼저 볼 수 있는 `관찰/주의/경계` 경보를 3개 이내로 요약한다. | Done | 집중도, 3일 이내 high 중요 일정, 시장 스트레스, 환율, 신규 공시를 경보로 압축. daily report `초보자 경보`와 `context today`의 `alerts`에 반영. `scripts/verify.ps1` PASS, 46 tests, coverage 89%. |
| Live data key setup | 실제 데이터 수집에 필요한 키와 User-Agent 준비 절차를 문서화한다. | Done | `SECRETS_SETUP.md`, `.env.example`, `scripts/live-env.example.ps1`, `scripts/register-fred-key.ps1` 추가. `.env`, `.env.*`는 git 제외. Windows 사용자 환경변수 fallback을 지원해 Codex 재시작 없이 FRED/OpenDART/SEC 설정 인식 확인. |
| OpenDART live key | 국내 공시 live 수집용 OpenDART 인증키 발급 상태를 추적한다. | Done | Windows 사용자 환경변수 `OPENDART_API_KEY` 인식 확인. `stockrisk sources status`에서 OpenDART ready. `stockrisk filings dart --live` 실제 공시 수집 성공. |
| SEC EDGAR live User-Agent | 미국 공시 live 수집용 SEC User-Agent 설정 상태를 추적한다. | Needs review | Windows 사용자 환경변수 `STOCKRISK_SEC_USER_AGENT` 인식 확인. `stockrisk sources status`에서 SEC EDGAR ready. 현재 SEC endpoint가 `HTTP 403 Forbidden`을 반환해 fixture fallback과 실패 원인 표시로 처리. |
| Tooling review | 추가 DOCX 가이드를 기준으로 외부 도구와 수집 방식 우선순위를 재검토한다. | Done | `TOOLING_REVIEW.md` 작성. 초기 백엔드는 OpenBB/MCP가 아니라 공식 데이터 수집기 + SQLite 캐시 + 규칙 엔진으로 재정렬. `DATA_SOURCES.md`, `IMPLEMENTATION_PLAN.md` 반영. |
| Development workflow | 개발-검토-수정-검증 루프와 collector 개발 순서를 문서화한다. | Done | `DEVELOPMENT_WORKFLOW.md`, `COLLECTOR_ROADMAP.md` 작성. `IMPLEMENTATION_PLAN.md`, `VERIFY.md`, `RUNBOOK.md`에서 참조하도록 동기화. |
| Codex Skill | `주식 스킬` 명시 호출 시 Stock Risk Copilot을 실행하는 Skill을 제공한다. | Done | 프로젝트 `skills/stock-skill` 제공. 새 컴퓨터에서는 Codex skill 디렉터리에 별도 설치/복사 필요. 명시 호출 전용 유지. 답변은 한국어 기업명/ETF명 우선, 영어 티커는 보조 표기로 변경. |
| Data intelligence foundation | 넓은 데이터 수집과 시각화 고도화를 위한 데이터 신뢰도와 차트용 JSON 기반을 만든다. | Done | `stockrisk data health`, daily report `데이터 신뢰도`, context `data_quality`/`visuals` payload 추가. `scripts/verify.ps1` PASS, 47 tests, coverage 90%. |
| Visual risk dashboard V1 | 위험 점수, 신뢰도, treemap, waterfall, timeline을 한 화면에서 보는 로컬 대시보드를 만든다. | Done | `stockrisk dashboard build` 추가. `reports/dashboard.html` 생성. Chrome headless 렌더링에서 Plotly graph 5개와 SVG 15개 확인. `scripts/verify.ps1` PASS, 51 tests, coverage 90%. |
| ETF hidden exposure analysis | 직접 보유와 ETF 내부 보유가 겹치는 실질 노출 위험을 계산한다. | Done | `data/fixtures/etf_holdings.json`, `stockrisk etf exposure`, context `etf_exposure`/`visuals.hidden_exposure`, daily report `ETF 숨은 노출` 추가. 보유 ETF가 없으면 해당 없음으로 표시. `scripts/verify.ps1` PASS. |
| Alert automation | 위험 점수 급등, 일정 D-1, 공시 발생, 데이터 신뢰도 급락을 알림으로 전달한다. | Done | 파일 기반 1차 구현으로 `stockrisk alerts daily`와 `reports/alerts.md` 추가. 초보자 경보, 데이터 품질 알림, 상위 위험 근거를 분리. 금지 문구 검사 통과. |
| Codex onboarding documentation | 새 컴퓨터에서 Codex가 프로젝트를 연결한 직후 실행할 부트스트랩 문서를 제공한다. | Done | `CODEX_ONBOARDING.md` 추가. README/RUNBOOK/AGENTS에 연결. venv 생성, editable install, verify, 개인 데이터 위치, Skill 설치 주의점을 정리. |
| Public repository hygiene | 공개 저장소에는 구조, 코드, 테스트, 문서만 남기고 개인 데이터와 로컬 절대경로를 제외한다. | Done | `AGENTS.md`에 공개 커밋 금지 규칙 추가. 문서와 Skill에서 로컬 사용자 경로, 개인 예산/보유자산 문구, 전용 User-Agent 예시를 제거. |
| MCP integration | 자연어 도구 호출용 MCP 서버를 만든다. | Deferred | 현재는 Skill+CLI로 충분해 보류. 향후 `get_portfolio`, `generate_daily_report` 같은 도구가 필요할 때 진행. |
