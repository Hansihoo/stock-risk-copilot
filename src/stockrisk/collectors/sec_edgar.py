from __future__ import annotations

import csv
import json
import os
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from stockrisk.config import ProjectPaths
from stockrisk.env import get_env_value
from stockrisk.io.sqlite_cache import SQLiteCache
from stockrisk.logging_setup import utc_now
from stockrisk.models.filings import FilingItem, FilingSnapshot
from stockrisk.models.portfolio import Portfolio, PortfolioHolding

SEC_SOURCE = "sec_edgar"
SEC_USER_AGENT_ENV = "STOCKRISK_SEC_USER_AGENT"


def collect_sec_filings(
    paths: ProjectPaths,
    portfolio: Portfolio,
    env: Mapping[str, str] = os.environ,
    use_fixture: bool = False,
    live: bool = False,
    max_items_per_ticker: int = 5,
) -> FilingSnapshot:
    us_holdings = _us_holdings(portfolio.holdings)
    if not us_holdings:
        return FilingSnapshot(
            as_of=utc_now().isoformat(),
            source=SEC_SOURCE,
            filings=(),
            missing_data=("미국 보유 종목 없음",),
        )

    ticker_cik = load_ticker_cik(paths.sec_ticker_cik_csv)
    missing_cik = tuple(
        holding.ticker for holding in us_holdings if holding.ticker not in ticker_cik
    )

    if use_fixture:
        return _collect_from_fixture(
            paths.sec_submissions_json, us_holdings, ticker_cik, missing_cik
        )

    if not live:
        return FilingSnapshot(
            as_of=utc_now().isoformat(),
            source=SEC_SOURCE,
            filings=(),
            missing_data=(
                "SEC EDGAR live 수집 미실행",
                "live 수집은 명시적으로 요청할 때만 실행",
            )
            + _missing_cik_messages(missing_cik),
        )

    user_agent = get_env_value(env, SEC_USER_AGENT_ENV)
    if not user_agent:
        return FilingSnapshot(
            as_of=utc_now().isoformat(),
            source=SEC_SOURCE,
            filings=(),
            missing_data=("SEC EDGAR User-Agent 미설정",) + _missing_cik_messages(missing_cik),
        )

    return _collect_live(
        paths, us_holdings, ticker_cik, user_agent, missing_cik, max_items_per_ticker
    )


def load_ticker_cik(path: Path) -> Dict[str, str]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        result = {}
        for row in reader:
            ticker = str(row.get("ticker", "")).strip().upper()
            cik = normalize_cik(str(row.get("cik", "")).strip())
            if ticker and cik:
                result[ticker] = cik
        return result


def normalize_cik(value: str) -> str:
    digits = "".join(ch for ch in value if ch.isdigit())
    if not digits:
        return ""
    return digits.zfill(10)


def parse_submission_payload(
    ticker: str,
    cik: str,
    fallback_company_name: str,
    payload: Mapping[str, Any],
    max_items: int = 5,
) -> Tuple[FilingItem, ...]:
    company_name = str(payload.get("name") or fallback_company_name)
    recent = payload.get("filings", {}).get("recent", {})
    if not isinstance(recent, Mapping):
        return ()

    accession_numbers = _list_field(recent, "accessionNumber")
    forms = _list_field(recent, "form")
    filing_dates = _list_field(recent, "filingDate")
    report_dates = _list_field(recent, "reportDate")
    primary_documents = _list_field(recent, "primaryDocument")
    descriptions = _list_field(recent, "primaryDocDescription")

    row_count = min(len(accession_numbers), len(forms), len(filing_dates), max_items)
    filings: List[FilingItem] = []
    seen = set()
    for index in range(row_count):
        accession_number = accession_numbers[index]
        if not accession_number or accession_number in seen:
            continue
        seen.add(accession_number)
        filings.append(
            FilingItem(
                ticker=ticker.upper(),
                company_name=company_name,
                cik=cik,
                accession_number=accession_number,
                form_type=forms[index],
                filing_date=filing_dates[index],
                report_date=_optional_at(report_dates, index),
                primary_document=_optional_at(primary_documents, index),
                description=_optional_at(descriptions, index),
                source="SEC EDGAR",
            )
        )
    return tuple(filings)


def _collect_from_fixture(
    fixture_path: Path,
    holdings: Tuple[PortfolioHolding, ...],
    ticker_cik: Mapping[str, str],
    missing_cik: Tuple[str, ...],
) -> FilingSnapshot:
    if not fixture_path.exists():
        return FilingSnapshot(
            as_of=utc_now().isoformat(),
            source=SEC_SOURCE,
            filings=(),
            missing_data=("SEC EDGAR fixture 없음",) + _missing_cik_messages(missing_cik),
            fallback=True,
        )

    payload = _load_json(fixture_path)
    submissions = payload.get("submissions", {})
    if not isinstance(submissions, Mapping):
        return FilingSnapshot(
            as_of=str(payload.get("as_of", "")),
            source=SEC_SOURCE,
            filings=(),
            missing_data=("SEC EDGAR fixture 형식 오류",) + _missing_cik_messages(missing_cik),
            fallback=True,
        )

    filings: List[FilingItem] = []
    missing = list(_missing_cik_messages(missing_cik))
    for holding in holdings:
        ticker = holding.ticker.upper()
        if ticker not in ticker_cik:
            continue
        submission = submissions.get(ticker)
        if not isinstance(submission, Mapping):
            missing.append("SEC EDGAR fixture 누락: %s" % ticker)
            continue
        filings.extend(
            parse_submission_payload(
                ticker=ticker,
                cik=ticker_cik[ticker],
                fallback_company_name=holding.name,
                payload=submission,
            )
        )

    return FilingSnapshot(
        as_of=str(payload.get("as_of", utc_now().isoformat())),
        source=SEC_SOURCE,
        filings=tuple(filings),
        missing_data=tuple(missing),
        fallback=True,
    )


def _collect_live(
    paths: ProjectPaths,
    holdings: Tuple[PortfolioHolding, ...],
    ticker_cik: Mapping[str, str],
    user_agent: str,
    missing_cik: Tuple[str, ...],
    max_items_per_ticker: int,
) -> FilingSnapshot:
    cache = SQLiteCache(paths.cache_db)
    filings: List[FilingItem] = []
    missing = list(_missing_cik_messages(missing_cik))

    for holding in holdings:
        ticker = holding.ticker.upper()
        cik = ticker_cik.get(ticker)
        if not cik:
            continue
        cache_key = "submissions:%s" % cik
        result = _cached_or_fetch(cache, cache_key, cik, user_agent)
        if result.raw_text is None:
            missing.append("SEC EDGAR 수집 실패: %s (%s)" % (ticker, result.reason))
            continue
        try:
            payload = json.loads(result.raw_text)
        except json.JSONDecodeError:
            missing.append("SEC EDGAR JSON 파싱 실패: %s" % ticker)
            continue
        filings.extend(
            parse_submission_payload(
                ticker=ticker,
                cik=cik,
                fallback_company_name=holding.name,
                payload=payload,
                max_items=max_items_per_ticker,
            )
        )

    if not filings and missing and paths.sec_submissions_json.exists():
        fixture_snapshot = _collect_from_fixture(
            paths.sec_submissions_json,
            holdings,
            ticker_cik,
            missing_cik,
        )
        return FilingSnapshot(
            as_of=fixture_snapshot.as_of,
            source=SEC_SOURCE,
            filings=fixture_snapshot.filings,
            missing_data=tuple(missing) + fixture_snapshot.missing_data,
            fallback=True,
        )

    return FilingSnapshot(
        as_of=utc_now().isoformat(),
        source=SEC_SOURCE,
        filings=tuple(filings),
        missing_data=tuple(missing),
        fallback=False,
    )


class _FetchResult:
    def __init__(self, raw_text: Optional[str], reason: str = "") -> None:
        self.raw_text = raw_text
        self.reason = reason


def _cached_or_fetch(
    cache: SQLiteCache,
    cache_key: str,
    cik: str,
    user_agent: str,
) -> _FetchResult:
    cached = cache.get_text(SEC_SOURCE, cache_key)
    if cached is not None and cached.status == "ok":
        return _FetchResult(cached.raw_text)

    url = "https://data.sec.gov/submissions/CIK%s.json" % cik
    try:
        raw_text = _fetch_url(url, user_agent)
    except HTTPError as exc:
        reason = "HTTP %s %s" % (exc.code, exc.reason)
        cache.store_text(
            source=SEC_SOURCE,
            cache_key=cache_key,
            raw_text="",
            fetched_at=utc_now().isoformat(),
            status="error",
            missing_reason=reason,
        )
        return _FetchResult(None, reason)
    except (URLError, TimeoutError) as exc:
        reason = "network failure: %s" % exc
        cache.store_text(
            source=SEC_SOURCE,
            cache_key=cache_key,
            raw_text="",
            fetched_at=utc_now().isoformat(),
            status="error",
            missing_reason=reason,
        )
        return _FetchResult(None, reason)

    cache.store_text(
        source=SEC_SOURCE,
        cache_key=cache_key,
        raw_text=raw_text,
        fetched_at=utc_now().isoformat(),
        status="ok",
        content_type="application/json",
    )
    return _FetchResult(raw_text)


def _fetch_url(url: str, user_agent: str) -> str:
    request = Request(
        url,
        headers={
            "User-Agent": user_agent,
            "Accept": "application/json",
            "Accept-Encoding": "identity",
        },
    )
    with urlopen(request, timeout=15) as response:  # nosec: public SEC endpoint
        return response.read().decode("utf-8")


def _us_holdings(holdings: Iterable[PortfolioHolding]) -> Tuple[PortfolioHolding, ...]:
    return tuple(holding for holding in holdings if holding.market.upper() == "US")


def _missing_cik_messages(tickers: Tuple[str, ...]) -> Tuple[str, ...]:
    if not tickers:
        return ()
    return tuple("SEC CIK 매핑 누락: %s" % ticker for ticker in tickers)


def _load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        return {}
    return payload


def _list_field(payload: Mapping[str, Any], name: str) -> Tuple[str, ...]:
    value = payload.get(name, [])
    if not isinstance(value, list):
        return ()
    return tuple(str(item) for item in value)


def _optional_at(values: Tuple[str, ...], index: int) -> str:
    if index >= len(values):
        return ""
    return values[index]
