# Codex Onboarding

이 문서는 새 컴퓨터에서 Codex가 `Stock Risk Copilot` 프로젝트를 연결한 직후 바로 실행할 수 있게 만든 최소 인수인계 문서다.

## What This Project Is

`Stock Risk Copilot`은 개인 포트폴리오의 위험 신호를 로컬에서 수집, 계산, 설명, 시각화하는 도구다.

목표:

- 보유 종목, 가격, 환율, 일정, 공시, ETF 내부 구성, 거시 지표를 모은다.
- 데이터 신뢰도와 부족한 근거를 따로 표시한다.
- 초보자도 이해할 수 있는 Markdown 리포트와 HTML 대시보드를 만든다.
- Codex가 답변에 재사용할 JSON context를 제공한다.

비목표:

- 매수/매도 추천
- 목표가 예측
- 자동매매
- 확정적 수익률 예측

## Fresh Computer Setup

PowerShell에서 프로젝트 루트로 이동한다.

```powershell
cd <repo-root>
```

가상환경이 없으면 만든다.

```powershell
python -m venv .venv
```

패키지와 개발 의존성을 설치한다.

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

명령이 잡히는지 확인한다.

```powershell
.\.venv\Scripts\stockrisk.exe sources status
```

전체 검증을 실행한다.

```powershell
.\scripts\verify.ps1
```

검증 성공 기준:

- `ruff`, `mypy`, `pytest`, coverage 통과
- CLI smoke commands 통과
- `reports/daily_report.md` 생성
- `reports/dashboard.html` 생성
- `reports/alerts.md` 생성
- `reports/verification_report.md`에 `Overall Result: PASS`

## Immediate Usage

개인 포트폴리오 요약:

```powershell
.\.venv\Scripts\stockrisk.exe portfolio summary
```

Codex가 읽기 좋은 JSON context:

```powershell
.\.venv\Scripts\stockrisk.exe context today
```

일일 리스크 리포트:

```powershell
.\.venv\Scripts\stockrisk.exe report daily
```

시각화 대시보드:

```powershell
.\.venv\Scripts\stockrisk.exe dashboard build
```

알림 요약:

```powershell
.\.venv\Scripts\stockrisk.exe alerts daily
```

## Personal Data

실제 포트폴리오는 git에 올리지 않는다.

우선 사용 파일:

```text
data/private/portfolio.csv
```

선택 개인 메모:

```text
data/private/investor_profile.md
data/private/portfolio_snapshot_*.md
```

개인 파일이 없으면 샘플 파일을 사용한다.

```text
data/portfolio.csv
```

새 컴퓨터로 옮길 때는 `data/private/`의 개인 파일을 별도 보안 경로로 복사한다. 키, 토큰, 실제 계좌 정보는 repo에 넣지 않는다.

## Live Data Keys

키가 없어도 fixture 기반 검증과 리포트는 동작한다.

Live 수집을 켤 때만 아래 환경변수를 설정한다.

| Source | Environment Variable | Purpose |
| --- | --- | --- |
| OpenDART | `OPENDART_API_KEY` | 한국 공시 |
| SEC EDGAR | `STOCKRISK_SEC_USER_AGENT` | 미국 공시 요청 식별 |
| FRED | `FRED_API_KEY` | 거시 지표 |
| Alpha Vantage | `ALPHA_VANTAGE_API_KEY` | 선택 보조 뉴스/실적 |

상태 확인:

```powershell
.\.venv\Scripts\stockrisk.exe sources status
```

자세한 키 준비는 `SECRETS_SETUP.md`를 본다.

## Codex Usage

Codex가 이 프로젝트를 열면 먼저 읽을 문서:

```text
AGENTS.md
CODEX_ONBOARDING.md
README.md
PROJECT_STATUS.md
VERIFY.md
RUNBOOK.md
DATA_SOURCES.md
```

전역 Codex Skill은 새 컴퓨터에 자동으로 생기지 않을 수 있다.

프로젝트 안에는 원본 Skill이 있다.

```text
skills/stock-skill/SKILL.md
```

새 컴퓨터에서 `주식 스킬` 호출까지 쓰려면 이 폴더를 Codex skill 디렉터리로 복사하거나 설치한다. Skill 없이도 CLI와 문서만으로 프로젝트는 실행된다.

## Current Known Limits

- 뉴스/시사 수집기는 아직 연결되지 않았다.
- SEC EDGAR live는 환경과 endpoint 정책에 따라 403이 날 수 있다.
- 일부 미국 티커의 CIK 매핑은 보강이 필요하다.
- 가격/환율은 fixture 또는 일별 데이터 중심이며, 초단타용 실시간 체결 데이터가 아니다.

## Handoff Checklist

새 Codex 세션이 바로 확인할 것:

- `.\scripts\verify.ps1`
- `reports/verification_report.md`
- `.\.venv\Scripts\stockrisk.exe context today`
- `reports/daily_report.md`
- `reports/dashboard.html`
- `data/private/portfolio.csv` 존재 여부
- `.\.venv\Scripts\stockrisk.exe sources status`
