# Data Sources

## Report Evidence Policy

daily report와 Codex JSON context는 각 데이터 출처마다 다음 정보를 명시한다.

- source label
- collection status: `ok`, `fallback`, `partial`, `failed`, `not_collected`
- as-of timestamp
- item count
- basis/source path or provider name
- missing data or failure reason

수집 실패, 부분 수집, fallback 사용, 미수집 항목은 `수집 실패 알림`과 `collection_failures`에 표시한다.

## Principle

처음에는 fixture와 수동 CSV로 동작하는 로컬 MVP를 만든다. 외부 데이터 소스는 핵심 계산과 리포트가 안정화된 뒤 하나씩 추가한다.

고도화 단계에서는 공개/오픈소스 기반 데이터를 넓게 수집하되, 사용자가 보는 리포트에는 검증된 위험 신호만 좁게 노출한다.

```text
Raw Layer
  원본 API 응답, fixture, CSV, JSON, 공시 원문을 보관
Normalized Layer
  가격, 공시, 일정, 거시지표, 뉴스 이벤트를 공통 모델로 변환
Signal Layer
  포트폴리오에 실제로 연결되는 위험 신호와 근거만 선택
Visual Layer
  waterfall, treemap, heatmap, timeline용 JSON으로 제공
```

외부 데이터는 항상 아래 정보를 함께 기록한다.

- source name
- fetched at
- data timestamp
- request status
- fallback 여부
- 부족한 데이터 여부

## Local Data

| Data | Location | Required | Purpose |
| --- | --- | --- | --- |
| Private portfolio | `data/private/portfolio.csv` | Optional | 실제 보유 종목. `weight` 비중표 또는 `quantity`/`average_price`/`current_price` 기반 아이템 형식을 지원하며, 있으면 샘플보다 우선 사용 |
| Investor profile | `data/private/investor_profile.md` | Optional | 사용자 설정, 위험 선호, 투자 계획 메모 |
| Portfolio snapshot | `data/private/portfolio_snapshot_*.md` | Optional | 사용자가 제공한 캡처/텍스트 기반 보유 정보 스냅샷 |
| Sample portfolio | `data/portfolio.csv` | Yes | 샘플/폴백 보유 종목과 비중 |

개인 포트폴리오 CSV가 수량 기반 아이템 형식이면 `fx_rate_krw`를 사용해 평가금액과 비중을 원화 기준으로 계산한다. 비상장/수동 입력 자산은 `market=PRIVATE`, `price_source=manual`, `liquidity=private`로 기록하고 공개 가격 API 자동 갱신 대상에서 제외한다.
| Inbox files | `data/inbox/` | Optional | 사용자가 제공한 캡처, CSV, 텍스트 원본 |
| History snapshots | `data/history/` | Optional | 날짜별 포트폴리오/컨텍스트 스냅샷 |
| Weekly events fixture | `data/fixtures/events_week.json` | MVP Yes | 경제 이벤트 테스트 |
| Market snapshot fixture | `data/fixtures/market_snapshot.json` | MVP Yes | 시장 위험 테스트 |
| Price snapshot fixture | `data/fixtures/price_snapshot.json` | MVP Yes | 가격/환율과 지정 예산 기준 가능 수량 테스트 |
| Recent filings fixture | `data/fixtures/filings_recent.json` | Later | 공시 처리 테스트 |
| ETF holdings fixture | `data/fixtures/etf_holdings.json` | Optional | ETF 내부 구성 기반 숨은 노출 분석 |

## External Sources

| Source | Data | Priority | Failure Handling |
| --- | --- | --- | --- |
| FinanceDataReader | 미국 주식/ETF, 환율 일별 가격 | High | fixture 가격 fallback |
| pykrx | 한국 주식 일별 가격 확장 | Medium | fixture 가격 fallback |
| FRED | 금리, CPI, 실업률 | High | 매크로 데이터 부족 |
| OpenDART | 한국 공시 | High | 한국 공시 데이터 부족 |
| SEC EDGAR | 미국 공시 | High | 현재 403이면 실패 원인 표시 후 fixture fallback |
| Fed / BLS public calendars | FOMC, CPI, 고용지표 일정 | High | 미국 일정 데이터 부족 |
| BOK | 한국 금통위 일정 | Medium | 한국 일정 데이터 부족 |
| GDELT or news source | 뉴스 이벤트 | Low | 뉴스 데이터 부족 |

## Local Source Status

외부 데이터 개발은 API 키 없이도 시작한다. 키가 없으면 수집기를 비활성 상태로 보고 리포트에는 `부족한 데이터`로 남긴다.

```powershell
stockrisk sources status
```

환경변수:

| Source | Environment Variable | Required For |
| --- | --- | --- |
| OpenDART | `OPENDART_API_KEY` | 한국 공시 수집 |
| SEC EDGAR | `STOCKRISK_SEC_USER_AGENT` | 미국 EDGAR 요청 식별. API key는 필요 없음 |
| FRED | `FRED_API_KEY` | 거시 지표 수집 |
| FinanceDataReader | None | 미국 주식/ETF, 환율 가격 수집 |
| pykrx | None | 한국 주식 가격 확장 |
| Alpha Vantage | `ALPHA_VANTAGE_API_KEY` | 뉴스/실적/transcript 보조 호출 |

## ETF Holdings Policy

ETF 내부 구성 데이터는 보유 종목과 중복되는 실질 노출을 찾기 위한 보조 데이터다.

초기 구현은 `data/fixtures/etf_holdings.json`를 사용한다.

처리 원칙:

- 보유 ETF가 fixture registry에 없으면 해당 없음 또는 데이터 부족으로 표시한다.
- 직접 보유와 ETF 내부 보유가 겹칠 때만 위험 신호를 강화한다.
- ETF 내부 구성 비중은 시점에 따라 바뀌므로 리포트에는 기준시점을 표시한다.
- 이 계산은 매수/매도 판단이 아니라 집중 위험 설명에만 사용한다.

## Source Integration Order

1. Fixture files
2. SQLite cache and shared collector metadata
3. OpenDART
4. SEC EDGAR
5. FRED
6. Fed / BLS / BEA public calendars
7. FinanceDataReader daily price data
8. pykrx for Korean market extension
9. Alpha Vantage only for event-based supplemental calls
10. OpenBB / MCP as an analysis interface after collectors are stable
11. News data

## Tooling Decision

The project should not build a custom prediction engine first.

Use official data and mature open-source wrappers as the source of facts, then run a local rules engine and beginner report generator.

Initial architecture:

```text
official/public data collectors
  -> SQLite cache
  -> normalized snapshots
  -> rules engine
  -> beginner risk report
```

OpenBB and MCP are useful, but they should not be the first backend for scheduled collection. They are better as an interactive analysis layer after the local collectors, cache, and report flow are stable.

See `TOOLING_REVIEW.md` for the detailed review based on the additional DOCX guide.

## Caching

외부 응답은 디버깅을 위해 `data/cache/raw/`에 저장한다.

파일명 예:

```text
data/cache/raw/20260613T090000Z_fred_dgs10.json
data/cache/raw/20260613T090000Z_sec_nvda_submissions.json
data/cache/raw/20260613T090000Z_opendart_005930_filings.json
```

캐시는 민감한 사용자 포트폴리오와 외부 공개 데이터를 섞지 않는다.

## Data Quality Policy

데이터가 불확실하면 점수를 과하게 확정하지 않는다.

예:

- 이벤트 일정은 확인됐지만 예상치가 없으면 "이벤트 위험 있음, 수치 영향은 확인 필요"
- 금리 데이터가 오래됐으면 "최근 금리 데이터 부족"
- 공시 API 실패 시 "공시 위험 없음"이 아니라 "공시 데이터 부족"

`stockrisk data health`는 daily report의 근거 데이터를 기준으로 데이터 신뢰도를 0~100점으로 계산한다.

초기 가중치:

| Source | Weight | Reason |
| --- | ---: | --- |
| Portfolio | 25 | 사용자 보유 정보가 모든 계산의 기준 |
| Prices | 20 | 가격, 환율, 예산 계산의 핵심 |
| Market | 15 | 거시/변동성 위험의 핵심 |
| Events | 15 | CPI/FOMC/실적 일정 위험 |
| Filings | 15 | 보유 종목별 공시 위험 |
| News | 10 | 보조 이벤트. 노이즈가 많아 낮은 가중치 |

상태별 점수:

| Status | Score |
| --- | ---: |
| `ok` | 100 |
| `fallback` | 72 |
| `partial` | 55 |
| `failed` | 18 |
| `not_collected` | 0 |
