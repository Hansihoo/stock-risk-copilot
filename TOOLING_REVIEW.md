# Tooling Review

- 작성일: 2026-06-13
- 기준 문서: 사용자 제공 설계 가이드 DOCX(저장소 미포함)
- 목적: 현재 프로젝트가 직접 추천 로직을 만드는 대신 어떤 기존 도구와 데이터 소스를 써야 하는지 재검토

## 결론

이 프로젝트의 방향은 `AI 추천 봇`보다 `공식 데이터 기반 위험 감지 리포트 봇`에 더 잘 맞는다.

초기 핵심은 OpenBB/MCP가 아니라 아래 조합이다.

```text
공식 데이터 수집기
-> SQLite 캐시
-> 재계산 가능한 규칙 엔진
-> 한국어 초보자용 리포트
-> 필요 시 Codex/Skill/MCP가 결과를 읽음
```

즉, 프로젝트가 직접 해야 할 일은 투자 모델을 새로 발명하는 것이 아니라, 공식 데이터와 검증된 오픈소스 래퍼를 안정적으로 연결하고 “왜 위험한지”를 설명하는 것이다.

## 우선 적용할 도구

| 우선순위 | 도구/소스 | 역할 | 프로젝트 적용 판단 |
| ---: | --- | --- | --- |
| 1 | OpenDART | 한국 기업 공시, 고유번호, 주요 공시 이벤트 | 초기 MVP 이후 가장 먼저 연결 |
| 2 | SEC EDGAR | 미국 기업 filings, submissions, XBRL facts | 미국 보유 종목 위험 감지의 핵심 |
| 3 | FRED | 금리, CPI, GDP, 실업률 등 거시 지표 | 시장 위험 설명의 핵심 |
| 4 | FOMC/BLS/BEA 공식 일정 | 발표 일정, 이벤트 캘린더 | 오늘/내일 일정 위험 감지 |
| 5 | FinanceDataReader | 일별 주가, 지수, 환율, VIX 등 빠른 수집 | 가격/시장 스냅샷의 생산성 도구 |
| 6 | pykrx | 한국 시장 가격, 수급, 펀더멘털 | 국내주식 확장 시 연결 |
| 7 | dart-fss / edgartools | 공시 파싱 생산성 향상 | 공시 원문 파싱 단계에서 검토 |
| 8 | Alpha Vantage | 뉴스, earnings, transcript 보조 | 무료 한도가 작으므로 이벤트성 보조 호출만 |
| 9 | OpenBB ODP/MCP | 대화형 분석, 여러 공급자 통합 | 수집 백엔드가 안정된 뒤 보조 인터페이스로 사용 |
| 10 | TradingView/Quartr/Koyfin | 사람이 보는 검증 UI와 알림 | 자동 백엔드가 아니라 수동 확인 보조 |

## 방법 변경

기존 계획은 `외부 데이터 수집기`가 다소 포괄적이었다. 이제는 아래 순서로 바꾼다.

1. SQLite 캐시와 collector 공통 인터페이스를 먼저 만든다.
2. OpenDART, SEC EDGAR, FRED, 공식 일정 데이터를 우선 연결한다.
3. FinanceDataReader와 pykrx는 편의 수집기로 쓰되, 중요한 판단은 공식 원천과 교차검증한다.
4. Alpha Vantage는 무료 한도 때문에 상시 수집에 쓰지 않는다.
5. OpenBB/MCP는 초기 수집 백엔드가 아니라, 사람이 질문할 때 더 파고드는 대화형 분석 레이어로 둔다.

## 프로젝트에 바로 추가할 기능

| 기능 | 설명 | 완료 기준 |
| --- | --- | --- |
| SQLite 캐시 | 외부 응답 원문과 정규화 결과를 저장 | 같은 요청은 캐시에서 재사용, 출처/시각/상태 기록 |
| Collector base | 모든 수집기가 같은 결과 형식 반환 | 성공/실패/부족 데이터가 동일한 구조로 기록 |
| Official calendar collector | FOMC, CPI, GDP 등 일정 적재 | 오늘/내일/7일 이내 이벤트 위험 계산 |
| EDGAR collector | 보유 미국 종목 신규 filing 감지 | User-Agent, rate limit, accession 캐시 적용 |
| OpenDART collector | 보유 한국 종목 신규 공시 감지 | corp_code 캐시, rcept_no 중복 제거 적용 |
| FRED collector | 금리, CPI, 실업률 등 거시 지표 적재 | series_id별 TTL 캐시와 데이터 시각 표시 |
| Beginner rules | 관찰/주의/경계 3단계 경보 | 초보자가 볼 행동 문장 3개 이내로 요약 |

## 추천 기능과의 관계

이 문서는 “수익을 예측하는 추천 엔진”보다 “위험 신호를 놓치지 않는 브리핑 봇”에 초점을 둔다.

월별 투자 후보 비교를 계속 제공하려면, 비교 결과는 아래 데이터가 붙은 뒤에만 신뢰도가 올라간다.

- 현재가와 환율
- 보유 비중과 ETF 중복 노출
- 보유 종목의 공시/실적 일정
- 시장 스트레스 지표
- 최근 거시 이벤트

따라서 단기적으로는 “어디를 사라”보다 “현재 보유 구조에서 이번 달 추가 후보의 위험과 중복이 어떤지”를 먼저 설명하는 방식이 더 적합하다.

## 확인한 공식 근거

- SEC EDGAR는 공정 접근 정책상 요청 제한과 효율적 스크립팅을 요구한다: https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data
- FRED API는 모든 요청에 API key가 필요하다: https://fred.stlouisfed.org/docs/api/api_key.html
- OpenDART는 요청 제한 초과 오류를 제공하며 일반적으로 20,000건 이상에서 발생한다고 안내한다: https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS005&apiId=2020039
- Alpha Vantage는 표준 무료 사용량을 하루 25회로 안내한다: https://www.alphavantage.co/premium/
- FinanceDataReader는 금융 데이터 reader/crawler로 설명된다: https://github.com/financedata/financedatareader
- OpenBB ODP는 오픈소스 데이터 플랫폼이며 MCP 서버를 제공한다: https://docs.openbb.co/odp/python/extensions/interface/openbb-mcp
