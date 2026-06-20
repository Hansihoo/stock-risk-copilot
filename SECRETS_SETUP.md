# API 키와 토큰 준비 가이드

이 문서는 Stock Risk Copilot을 fixture 기반 MVP에서 실제 데이터 수집 단계로 확장할 때 필요한 키를 정리합니다.

결론부터 말하면, 지금 완성된 MVP를 실행하는 데는 키가 필요 없습니다. 다만 live 데이터 수집을 켜려면 아래 값이 필요합니다.

## 필요한 값 요약

| 항목 | 꼭 필요한가 | 비용 | 네가 개입해야 하는 시점 | 환경변수 |
| --- | --- | --- | --- | --- |
| FRED API key | 거시 지표 live 수집 시 필요 | 무료 계정 기반 | FRED 사이트 로그인 후 key 발급 | `FRED_API_KEY` |
| OpenDART API key | 국내 공시 live 수집 시 필요 | 무료 | OpenDART 회원가입/인증키 신청 | `OPENDART_API_KEY` |
| SEC EDGAR User-Agent | 미국 공시 live 수집 시 필요 | 무료, API key 아님 | 식별용 이메일/문구 결정 | `STOCKRISK_SEC_USER_AGENT` |
| Alpha Vantage API key | 선택 사항 | 무료 한도 작음 | 나중에 뉴스/실적 보조 호출을 붙일 때 | `ALPHA_VANTAGE_API_KEY` |

## 1. FRED API key

용도:

- 미국 10년물 금리
- 기준금리
- CPI
- 실업률 같은 거시 지표 수집

공식 문서:

```text
https://fred.stlouisfed.org/docs/api/api_key.html
```

해야 할 일:

1. FRED 계정으로 로그인한다.
2. API key 발급 화면에서 key를 생성한다.
3. 발급받은 값을 `FRED_API_KEY`로 설정한다.

프로젝트에서 확인하는 명령:

```powershell
stockrisk macro fred --live
```

## 2. OpenDART API key

용도:

- 국내 보유 종목의 신규 공시 수집
- 삼성전자, SK하이닉스 같은 한국 종목 공시 확인

공식 사이트:

```text
https://opendart.fss.or.kr/
```

인증키 신청 페이지:

```text
https://opendart.fss.or.kr/uss/umt/EgovMberInsertView.do
```

해야 할 일:

1. OpenDART에 접속한다.
2. 회원가입 또는 로그인한다.
3. 인증키 신청/관리 메뉴에서 API 인증키를 신청한다.
4. 발급된 값을 `OPENDART_API_KEY`로 설정한다.

주의:

- OpenDART 인증키는 신청 직후 바로 발급되지 않을 수 있습니다.
- 승인 또는 발급 완료 전까지는 fixture 기반 검증을 유지합니다.
- 키가 준비되면 그때 `OPENDART_API_KEY`를 등록하고 live 수집을 켭니다.

프로젝트에서 확인하는 명령:

```powershell
stockrisk filings dart --live
```

## 3. SEC EDGAR User-Agent

SEC EDGAR는 API key를 요구하지 않습니다. 대신 요청자를 식별할 수 있는 User-Agent가 필요합니다.

공식 안내:

```text
https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data
```

설정 예시:

```powershell
$env:STOCKRISK_SEC_USER_AGENT = "StockRiskCopilot contact@example.com"
```

프로젝트에서 확인하는 명령:

```powershell
stockrisk filings sec --live
```

## 4. 키를 어디에 넣는가

가장 단순한 방법은 PowerShell 세션에 직접 넣는 것입니다.

```powershell
$env:FRED_API_KEY = "발급받은-FRED-key"
$env:OPENDART_API_KEY = "발급받은-OpenDART-key"
$env:STOCKRISK_SEC_USER_AGENT = "StockRiskCopilot contact@example.com"
```

값이 잘 들어갔는지 확인:

```powershell
stockrisk sources status
```

FRED 키는 아래 스크립트로 숨김 입력 후 Windows 사용자 환경변수에 저장할 수도 있습니다.

```powershell
.\scripts\register-fred-key.ps1
```

이 스크립트는 다음을 자동으로 수행합니다.

- FRED API key를 화면에 보이지 않게 입력받음
- 현재 Windows 사용자 환경변수 `FRED_API_KEY`에 저장
- 현재 PowerShell 세션에도 즉시 반영
- `stockrisk sources status` 확인
- `stockrisk macro fred --live` 확인

프로그램은 현재 PowerShell 프로세스에 키가 없어도 Windows 사용자 환경변수에 저장된 값을 자동으로 다시 확인합니다. 그래서 Codex나 터미널을 재시작하지 않아도 `stockrisk sources status`와 live 수집 명령에서 저장된 키를 사용할 수 있습니다.

## 5. 내가 계속 진행할 수 있는 방식

사용자 개입이 필요한 순간:

- FRED 로그인과 API key 발급
- OpenDART 회원가입/로그인과 인증키 발급
- SEC User-Agent에 넣을 이메일 또는 식별 문구 결정

Codex가 이어서 할 수 있는 일:

- 환경변수 이름과 로딩 방식 정리
- live 수집 명령 실행
- 실패 로그 확인
- API 응답 형식 수정
- 캐시 저장
- fixture와 live 결과 비교
- daily report에 live 수집 결과 반영
- `scripts/verify.ps1` 재검증

## 6. 키를 절대 올리면 안 되는 곳

아래 파일에는 실제 키를 넣지 않습니다.

```text
README.md
SECRETS_SETUP.md
.env.example
scripts/live-env.example.ps1
```

실제 키는 로컬 PowerShell 세션이나 git에서 제외되는 개인 파일에만 둡니다.

현재 `.gitignore`는 `.env`, `.env.*`, `data/private/*`를 제외하도록 설정되어 있습니다.

## 7. 다음 진행 순서

1. FRED key는 등록되어 있으므로 `stockrisk macro fred --live`를 우선 사용한다.
2. OpenDART key는 승인/발급 완료 후 `OPENDART_API_KEY`로 등록한다.
3. SEC User-Agent에 사용할 이메일 또는 식별 문구를 정한다.
4. `stockrisk sources status`로 인식 여부를 확인한다.
5. `stockrisk filings dart --live`, `stockrisk filings sec --live`를 준비된 순서대로 검증한다.
6. 실패한 항목은 로그를 보고 수집기를 수정한다.
7. 통과한 live 데이터를 daily report에 연결한다.
