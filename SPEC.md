# Stock Risk Copilot Specification

## Purpose

`stock-risk-copilot`은 개인 포트폴리오의 위험 신호를 감지하고 초보자도 이해할 수 있게 설명하는 로컬 도구다.

사용자가 알고 싶은 질문은 다음과 같다.

- 오늘 내 포트폴리오에서 놓치고 있는 위험은 무엇인가?
- 사람들이 시장을 위험하다고 말할 만한 이유가 있는가?
- 그 위험이 내 보유 종목과 어떻게 연결되는가?
- 오늘 확인해야 할 데이터는 무엇인가?

## Non-Goals

아래 기능은 이 프로젝트의 목표가 아니다.

- 특정 종목 매수/매도 추천
- 내일 주가 또는 수익률의 확정적 예측
- 자동매매
- 목표가 산정
- 투자 자문처럼 보이는 지시형 문장 생성

## Primary User

주식 초보자 또는 중급 개인 투자자. 금융 지표 이름은 들어봤지만 금리, 환율, CPI, 공시, 섹터 집중도가 본인 포트폴리오에 왜 중요한지 빠르게 연결해서 이해하고 싶어 한다.

## MVP Scope

1차 개인용 MVP는 아래를 포함한다.

- `data/portfolio.csv`에서 보유 종목 읽기
- 종목별 비중, 섹터 비중, 테마 비중 계산
- 포트폴리오 집중 위험 계산
- 수동/fixture 기반 이벤트 캘린더 처리
- fixture 기반 시장 위험 신호 처리
- 위험 점수와 위험 등급 계산
- 초보자용 `reports/daily_report.md` 생성
- CLI 명령 제공
- 검증 스크립트와 구조화 로그 제공

외부 API 연동은 MVP 이후 단계적으로 붙인다.

## CLI Commands

최소 CLI는 아래 명령을 제공한다.

```powershell
stockrisk portfolio summary
stockrisk events week
stockrisk macro snapshot
stockrisk report daily
stockrisk context today
```

## Risk Score

전체 위험 점수는 0~100 범위로 계산한다.

```text
전체 위험 점수 =
포트폴리오 집중 위험
+ 시장 위험
+ 이벤트 위험
+ 공시/실적 위험
+ 뉴스/시사 위험
```

초기 MVP에서는 공시/실적 위험과 뉴스/시사 위험을 "데이터 부족" 또는 fixture 기반 점수로 처리한다.

| Score | Grade |
| ---: | --- |
| 0-30 | 낮음 |
| 31-60 | 중간 |
| 61-80 | 높음 |
| 81-100 | 매우 높음 |

## Report Requirements

`reports/daily_report.md`는 최소한 아래 섹션을 포함한다.

- 오늘 포트폴리오 위험도
- 핵심 이유
- 영향을 받을 수 있는 보유 종목
- 초보자용 설명
- 사실 / 해석 / 추정 / 모르는 것
- 오늘 확인할 것
- 부족한 데이터

## Done Criteria

MVP는 아래 조건을 만족하면 완료로 본다.

- 샘플 `portfolio.csv`로 모든 CLI 명령이 성공한다.
- `stockrisk report daily`가 `reports/daily_report.md`를 생성한다.
- 리포트가 필수 섹션을 모두 포함한다.
- 리포트에 직접 매수/매도 지시가 없다.
- `scripts/verify.ps1`가 전체 검증을 통과한다.
- 검증 결과가 `reports/verification_report.md`에 남는다.
- 런타임 로그와 구조화 이벤트 로그가 생성된다.
