---
name: stock-skill
description: Use only when the user explicitly says "주식 스킬" or "$stock-skill". Runs a local Stock Risk Copilot checkout to update/read portfolio risk reports and answer in Korean with Korean company/ETF names first. Do not use for general stock, finance, investing, coding, or market questions unless that exact trigger phrase is present.
---

# Stock Skill

## Scope

Use this skill only after the explicit trigger phrase `주식 스킬` or `$stock-skill`.

This skill operates a local Stock Risk Copilot project checkout.

Set the project root to the repository checkout that contains `pyproject.toml` and `src/stockrisk`.

It is a risk briefing tool, not an investing advice tool. Never give direct buy/sell instructions, target prices, or certain predictions.

## Default Workflow

1. Set the project root to the repository checkout that contains `pyproject.toml`.
2. Read `PROJECT_STATUS.md` when resuming development or diagnosing state.
3. For a normal risk check, run:

```powershell
.\.venv\Scripts\python.exe -m stockrisk.cli --root <repo-root> report daily
```

4. Read `reports/daily_report.md`.
5. Answer in Korean with:
   - 전체 위험도
   - 핵심 이유
   - 영향을 받을 수 있는 보유 종목
   - 오늘 확인할 것
   - 부족한 데이터

## Answer Style

Use Korean company and ETF names first. Treat English tickers as optional helper labels, not the main label.

- Prefer `아마존` over `AMZN`.
- Prefer `마이크로소프트` over `MSFT`.
- Prefer `나스닥100 ETF` or `나스닥100 저가형 ETF` over `QQQ` or `QQQM`.
- Prefer `미국 전체시장 ETF` over `VTI`.
- Prefer `알파벳/구글`, `엔비디아`, `메타`, `브로드컴`, `테슬라`, `팔란티어`, `존슨앤드존슨`, `코카콜라`, `제이피모건 인컴 ETF`, `로봇/AI ETF`, and `크리스퍼 테라퓨틱스` when those names are relevant.

When a ticker is useful for order entry or disambiguation, put it in parentheses after the Korean name on first mention, for example `아마존(AMZN)`. Continue with the Korean name afterward.

When the user asks what to add or compare, do not limit the analysis to current holdings. Include suitable new global large-cap or ETF candidates when they fit the user's stated preference, while clearly distinguishing:

- current holdings
- new candidates
- risk-management alternatives

For monthly investment questions, calculate whether the suggested combination fits the user's configured budget using current or clearly stated approximate prices and FX assumptions. If prices are fresh-market dependent, browse or say the estimate basis.

## Useful Commands

Run all verification:

```powershell
.\scripts\verify.ps1
```

Portfolio summary:

```powershell
.\.venv\Scripts\python.exe -m stockrisk.cli --root <repo-root> portfolio summary
```

Weekly events:

```powershell
.\.venv\Scripts\python.exe -m stockrisk.cli --root <repo-root> events week
```

Market snapshot:

```powershell
.\.venv\Scripts\python.exe -m stockrisk.cli --root <repo-root> macro snapshot
```

Codex context JSON:

```powershell
.\.venv\Scripts\python.exe -m stockrisk.cli --root <repo-root> context today
```

## Personal Data

Prefer private user data over sample data.

- Real portfolio: `data/private/portfolio.csv`
- Investor profile: `data/private/investor_profile.md`
- Portfolio snapshots: `data/private/portfolio_snapshot_*.md`
- Sample fallback: `data/portfolio.csv`
- User-provided images/text/files: `data/inbox/`
- Historical snapshots: `data/history/`
- Generated reports: `reports/`
- Runtime logs: `logs/`

Do not commit private portfolio data, inbox files, generated reports, or logs.

When the user asks about "내 정보", "내 투자 정보", "내 투자 계획", or "내 프로필" after the explicit skill trigger, read `data/private/investor_profile.md` first. Then read the latest `data/private/portfolio_snapshot_*.md` if portfolio details are needed. Clearly separate:

- user-provided facts
- inferred interpretation
- missing information

If the user provides portfolio text or a screenshot, extract the holdings and write a normalized CSV with this schema:

```csv
ticker,name,market,sector,theme,weight,currency
```

If weight is unavailable but value amounts are available, calculate weight from total value. If neither weight nor value is available, ask for the missing information.

## Debugging

When something fails, inspect in this order:

1. `reports/verification_report.md`
2. `logs/stockrisk.log`
3. `logs/stockrisk-events.jsonl`
4. `PROJECT_STATUS.md`

If changing code, run `.\scripts\verify.ps1` before reporting completion.

## MCP

MCP is not required for the current workflow. Use the CLI through this skill unless a future task explicitly asks to expose tools such as `get_portfolio`, `get_market_snapshot`, or `generate_daily_report`.
