# Development Workflow

- 작성일: 2026-06-13
- 목적: 개발 -> 검토 -> 수정 -> 검증 루프를 프로젝트 표준으로 고정
- 적용 범위: 코드, 데이터 수집기, 리포트, 스킬, 문서 변경

## 기본 원칙

이 프로젝트는 `예측을 잘하는 AI`가 아니라 `근거 있는 위험 감지 시스템`을 만든다.

개발은 아래 순서로 반복한다.

```text
문제 정의
-> 계약 정의
-> 테스트/fixture 작성
-> 최소 구현
-> 자기 검토
-> 자동 검증
-> 실패 수정
-> 문서/상태 동기화
```

이 루프는 TDD의 `Red -> Green -> Refactor`, 계약 우선 개발, PR 리뷰 체크리스트, 런타임 스모크 검증을 합친 방식이다.

## Feature State Machine

모든 기능은 아래 상태 중 하나여야 한다.

| Status | Meaning |
| --- | --- |
| Not started | 아직 설계만 있음 |
| Contracted | 입력/출력/실패 방식이 문서화됨 |
| In progress | 구현 중 |
| Needs repair | 검증 실패 또는 리뷰 지적 있음 |
| Verified | 단위/CLI/리포트 검증 통과 |
| Done | 문서와 `PROJECT_STATUS.md`까지 동기화됨 |
| Deferred | 지금 범위에서 제외 |

`Done`은 코드가 돌아간다는 뜻만으로는 부족하다.

- 기능이 명시한 계약을 만족한다.
- 자동 검증이 통과한다.
- 실패했을 때 로그/리포트에 이유가 남는다.
- 관련 문서와 `PROJECT_STATUS.md`가 업데이트되어 있다.

## Per-Feature Development Loop

### 1. Problem Definition

각 기능 시작 전 한 문장으로 문제를 고정한다.

예:

```text
SEC EDGAR collector는 보유 미국 종목의 최신 filing을 가져오고, User-Agent가 없으면 실패가 아니라 데이터 부족으로 남긴다.
```

### 2. Contract First

구현 전 아래를 먼저 정한다.

| Item | Required Question |
| --- | --- |
| Input | 어떤 파일, 환경변수, API, fixture를 읽는가 |
| Output | 어떤 모델/JSON/리포트 항목을 생성하는가 |
| Cache key | 같은 요청을 어떻게 식별하는가 |
| Failure | 키 없음, 네트워크 실패, rate limit, 파싱 실패를 어떻게 표시하는가 |
| Verification | 어떤 테스트와 CLI로 완료를 증명하는가 |

### 3. Fixture First

외부 API 기능도 먼저 fixture로 검증한다.

필수 fixture:

- 정상 응답
- 빈 응답
- rate limit 또는 권한 오류
- 깨진 JSON/XML/HTML
- 기존 캐시가 있는 경우

네트워크 통합 테스트는 선택 사항이며, 기본 검증은 네트워크 없이 통과해야 한다.

### 4. Minimum Implementation

처음부터 모든 소스를 붙이지 않는다.

한 번에 하나의 source만 붙이고, 아래를 먼저 통과시킨다.

- 모델
- 캐시 저장
- 파서
- 실패 처리
- CLI 확인
- 리포트의 부족한 데이터 반영

### 5. Self Review

구현 뒤 아래 질문으로 자기 검토한다.

| Check | Question |
| --- | --- |
| Scope | 요청 범위를 넘는 리팩터링을 하지 않았는가 |
| Privacy | 개인 포트폴리오, 키, 로그가 git에 들어가지 않는가 |
| Failure | 외부 실패가 전체 리포트를 죽이지 않는가 |
| Source | 데이터 출처, 수집 시각, fallback 여부가 남는가 |
| Beginner UX | 초보자가 볼 문장이 행동 가능한가 |
| Korean names | 사용자 답변은 한국어 기업명/ETF명을 우선하는가 |
| Determinism | 네트워크 없이도 테스트가 통과하는가 |

### 6. Verification Gate

기능 단위 검증:

```powershell
python -m pytest tests -q
python -m ruff format --check .
python -m ruff check .
python -m mypy src
```

완료 검증:

```powershell
.\scripts\verify.ps1
```

검증 실패 시 다음 기능으로 넘어가지 않는다.

### 7. Repair Loop

검증 실패가 나면 아래 순서로 처리한다.

1. 첫 번째 실패 명령을 확인한다.
2. 실패를 `계약 오류`, `구현 오류`, `테스트 오류`, `환경 오류`, `문서 불일치` 중 하나로 분류한다.
3. 최소 수정한다.
4. 같은 검증을 재실행한다.
5. 통과하면 전체 검증을 재실행한다.
6. `PROJECT_STATUS.md`에 결과를 남긴다.

## Verification Matrix

| Layer | What It Proves | Command |
| --- | --- | --- |
| Format | 코드 스타일이 자동 정렬 가능 | `python -m ruff format --check .` |
| Lint | import, 단순 버그, 코드 냄새 확인 | `python -m ruff check .` |
| Type | 인터페이스 계약 확인 | `python -m mypy src` |
| Unit | 파서/계산/캐시/실패 처리 확인 | `python -m pytest tests -q` |
| Coverage | 핵심 경로를 테스트가 지나가는지 확인 | `python -m coverage report --fail-under=80` |
| CLI smoke | 사용자가 실행할 명령 확인 | `stockrisk ...` |
| Report policy | 매수/매도 지시 문구 방지 | `stockrisk.verify.report_checks` |
| Diagnostics | 로그와 검증 리포트 확인 | `stockrisk.verify.smoke_checks` |

## Runtime Validation

외부 수집 기능은 최소 세 가지 모드로 검증한다.

| Mode | Network | Keys | Expected Result |
| --- | --- | --- | --- |
| Fixture mode | No | No | 테스트와 리포트가 통과 |
| Missing-key mode | No | No | 데이터 부족으로 표시, exit code 0 |
| Live opt-in mode | Yes | User-provided | 캐시 저장, 출처/시각 표시 |

기본 검증은 `Fixture mode`와 `Missing-key mode`까지만 요구한다.

## Documentation Sync

기능 변경 시 함께 확인할 문서:

| Change Type | Required Docs |
| --- | --- |
| 새 CLI | `RUNBOOK.md`, `VERIFY.md`, `PROJECT_STATUS.md` |
| 새 데이터 소스 | `DATA_SOURCES.md`, `COLLECTOR_ROADMAP.md`, `PROJECT_STATUS.md` |
| 아키텍처 변경 | `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md` |
| 스킬 변경 | `skills/stock-skill/SKILL.md`, 전역 skill, `PROJECT_STATUS.md` |
| 검증 방식 변경 | `VERIFY.md`, `scripts/verify.ps1`, `PROJECT_STATUS.md` |

## Stop Conditions

아래 상황에서는 기능을 완료로 보지 않는다.

- `scripts/verify.ps1`가 실패한다.
- 외부 API 실패가 리포트 전체 실패로 번진다.
- 키/토큰/개인정보가 git 추적 대상에 들어간다.
- 데이터 출처와 수집 시각을 알 수 없다.
- 리포트가 직접 매수/매도 지시처럼 보인다.
- 문서와 코드가 서로 다른 명령이나 기능을 설명한다.
