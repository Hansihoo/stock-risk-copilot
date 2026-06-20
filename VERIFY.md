# Verification Plan

## Goal

사용자가 코드를 직접 확인하지 않아도 되도록, 검증 명령이 기능 완성 여부를 최대한 기계적으로 확인한다.

최종 검증 진입점은 다음 하나로 고정한다.

```powershell
.\scripts\verify.ps1
```

## Verification Layers

## 1. Static Checks

목적: 실행 전 잡을 수 있는 문제를 먼저 잡는다.

예상 명령:

```powershell
python -m ruff format --check .
python -m ruff check .
python -m mypy src
```

합격 기준:

- 포맷 차이 없음
- 린트 오류 없음
- 타입 오류 없음

## 2. Unit Tests

목적: 순수 계산과 입력 검증을 빠르게 확인한다.

예상 명령:

```powershell
python -m pytest tests -q
```

필수 테스트:

- portfolio CSV 읽기
- 잘못된 CSV 오류
- 집중도 계산
- 이벤트 위험 계산
- 시장 위험 계산
- 위험 점수 등급
- daily report 필수 섹션
- 금지 문구 검사

## 3. Coverage

목적: 테스트가 핵심 코드를 실제로 지나가는지 확인한다.

예상 명령:

```powershell
python -m coverage run -m pytest
python -m coverage report --fail-under=80
```

초기 목표는 80%로 시작하고, 핵심 모듈이 안정화되면 85~90%로 올린다.

## 4. CLI Smoke Tests

목적: 사용자가 실행할 명령이 실제로 동작하는지 확인한다.

예상 명령:

```powershell
stockrisk portfolio summary
stockrisk events week
stockrisk events official --fixture --today 2026-06-13
stockrisk macro snapshot
stockrisk macro fred --fixture
stockrisk prices snapshot --fixture --budget-krw 1000000
stockrisk report daily
stockrisk context today
stockrisk data health
stockrisk dashboard build
stockrisk alerts daily
stockrisk sources status
stockrisk etf exposure
stockrisk filings sec --fixture
stockrisk filings dart --fixture
```

합격 기준:

- 모든 명령 exit code 0
- 오류 없이 stdout 또는 출력 파일 생성
- `reports/daily_report.md` 생성
- `reports/dashboard.html` 생성
- `reports/alerts.md` 생성
- `data/cache/stockrisk.sqlite3` 생성
- `stockrisk data health`가 데이터 신뢰도 점수와 약한 근거를 출력
- `stockrisk dashboard build`가 비어 있지 않은 Plotly 기반 HTML을 생성
- `stockrisk etf exposure`가 ETF 내부 노출 분석 결과 또는 해당 없음 상태를 출력

## 5. Runtime Report Checks

목적: 생성된 리포트가 제품 목적을 지키는지 확인한다.

필수 섹션:

- 오늘 포트폴리오 위험도
- 핵심 이유
- 영향을 받을 수 있는 보유 종목
- ETF 숨은 노출
- 초보자용 설명
- 사실 / 해석 / 추정 / 모르는 것
- 오늘 확인할 것
- 부족한 데이터
- 데이터 신뢰도

금지 문구 예:

- 지금 사라
- 지금 팔아라
- 무조건 오른다
- 무조건 내린다
- 매수 추천
- 매도 추천

## 6. Diagnostics Checks

목적: 문제가 생겼을 때 확인할 흔적이 남는지 검증한다.

확인 파일:

- `logs/stockrisk.log`
- `logs/stockrisk-events.jsonl`
- `reports/verification_report.md`

합격 기준:

- 로그 파일이 생성된다.
- JSONL은 줄 단위 JSON으로 파싱 가능하다.
- 주요 이벤트에 `run_id`, `event`, `status`가 있다.
- 검증 리포트에 실행 시간, 성공/실패, 실패 명령이 기록된다.

## Verification Report

`scripts/verify.ps1`는 마지막에 `reports/verification_report.md`를 갱신한다.

리포트 형식:

```markdown
# Verification Report

- Run ID:
- Timestamp:
- Overall Result:
- Commands:
- Generated Artifacts:
- Failures:
- Next Fix:
```

## Stop Rule

검증 실패가 있으면 다음 마일스톤으로 넘어가지 않는다.

실패 시 처리 순서:

1. 실패 명령과 로그 확인
2. 원인 분류
3. 최소 수정
4. 같은 검증 재실행
5. 전체 검증 재실행
6. `PROJECT_STATUS.md` 갱신

## Review and Repair Loop

기능 개발은 `DEVELOPMENT_WORKFLOW.md`의 루프를 따른다.

```text
계약 정의
-> fixture/test 작성
-> 최소 구현
-> 자기 검토
-> 자동 검증
-> 실패 수정
-> 문서/상태 동기화
```

외부 데이터 수집기는 `COLLECTOR_ROADMAP.md`의 slice 단위로 검증한다. 기본 검증은 네트워크 없이 통과해야 하며, live test는 사용자가 키 또는 User-Agent를 제공했을 때만 선택적으로 실행한다.
