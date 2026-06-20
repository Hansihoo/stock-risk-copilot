from __future__ import annotations

import json
import os
import zipfile
from dataclasses import dataclass
from datetime import date, timedelta
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from stockrisk.config import ProjectPaths
from stockrisk.env import get_env_value
from stockrisk.io.sqlite_cache import SQLiteCache
from stockrisk.logging_setup import utc_now
from stockrisk.models.filings import FilingItem, FilingSnapshot
from stockrisk.models.portfolio import Portfolio, PortfolioHolding

DART_SOURCE = "opendart"
DART_API_KEY_ENV = "OPENDART_API_KEY"


@dataclass(frozen=True)
class DartCorp:
    corp_code: str
    corp_name: str
    stock_code: str


def collect_dart_filings(
    paths: ProjectPaths,
    portfolio: Portfolio,
    env: Mapping[str, str] = os.environ,
    use_fixture: bool = False,
    live: bool = False,
) -> FilingSnapshot:
    kr_holdings = _kr_holdings(portfolio.holdings)
    if not kr_holdings:
        return FilingSnapshot(
            as_of=utc_now().isoformat(),
            source=DART_SOURCE,
            filings=(),
            missing_data=("국내 보유 종목 없음",),
        )

    if use_fixture:
        corp_map = load_dart_corp_codes(paths.dart_corp_codes_xml)
        return _collect_from_fixture(paths.dart_filings_json, kr_holdings, corp_map)

    if not live:
        return FilingSnapshot(
            as_of=utc_now().isoformat(),
            source=DART_SOURCE,
            filings=(),
            missing_data=(
                "OpenDART live 수집 미실행",
                "live 수집은 명시적으로 요청할 때만 실행",
            ),
        )

    api_key = get_env_value(env, DART_API_KEY_ENV)
    if not api_key:
        return FilingSnapshot(
            as_of=utc_now().isoformat(),
            source=DART_SOURCE,
            filings=(),
            missing_data=("OpenDART API key 미설정",),
        )

    return _collect_live(paths, kr_holdings, api_key)


def load_dart_corp_codes(path: Path) -> Dict[str, DartCorp]:
    if not path.exists():
        return {}
    tree = ElementTree.parse(path)
    result = {}
    for item in tree.findall(".//list"):
        corp = DartCorp(
            corp_code=_node_text(item, "corp_code"),
            corp_name=_node_text(item, "corp_name"),
            stock_code=_node_text(item, "stock_code"),
        )
        if corp.stock_code and corp.corp_code:
            result[corp.stock_code] = corp
    return result


def parse_dart_list_payload(
    ticker: str,
    corp: DartCorp,
    payload: Mapping[str, Any],
) -> Tuple[FilingItem, ...]:
    filings = []
    seen = set()
    for item in payload.get("list", []):
        if not isinstance(item, Mapping):
            continue
        receipt_no = str(item.get("rcept_no", "")).strip()
        if not receipt_no or receipt_no in seen:
            continue
        seen.add(receipt_no)
        report_name = str(item.get("report_nm", "")).strip()
        filing_date = _format_dart_date(str(item.get("rcept_dt", "")).strip())
        filings.append(
            FilingItem(
                ticker=ticker,
                company_name=str(item.get("corp_name") or corp.corp_name),
                cik=corp.corp_code,
                accession_number=receipt_no,
                form_type=report_name or "공시",
                filing_date=filing_date,
                report_date=filing_date,
                primary_document="",
                description=report_name,
                source="OpenDART",
            )
        )
    return tuple(filings)


def _collect_from_fixture(
    fixture_path: Path,
    holdings: Tuple[PortfolioHolding, ...],
    corp_map: Mapping[str, DartCorp],
) -> FilingSnapshot:
    if not fixture_path.exists():
        return FilingSnapshot(
            as_of=utc_now().isoformat(),
            source=DART_SOURCE,
            filings=(),
            missing_data=("OpenDART fixture 없음",),
            fallback=True,
        )
    payload = _load_json(fixture_path)
    by_ticker = payload.get("filings", {})
    if not isinstance(by_ticker, Mapping):
        return FilingSnapshot(
            as_of=str(payload.get("as_of", "")),
            source=DART_SOURCE,
            filings=(),
            missing_data=("OpenDART fixture 형식 오류",),
            fallback=True,
        )

    filings: List[FilingItem] = []
    missing = []
    for holding in holdings:
        ticker = holding.ticker
        corp = corp_map.get(ticker)
        if corp is None:
            missing.append("OpenDART corp_code 매핑 누락: %s" % ticker)
            continue
        item = by_ticker.get(ticker)
        if not isinstance(item, Mapping):
            missing.append("OpenDART fixture 누락: %s" % ticker)
            continue
        filings.extend(parse_dart_list_payload(ticker, corp, item))

    return FilingSnapshot(
        as_of=str(payload.get("as_of", utc_now().isoformat())),
        source=DART_SOURCE,
        filings=tuple(filings),
        missing_data=tuple(missing),
        fallback=True,
    )


def _collect_live(
    paths: ProjectPaths,
    holdings: Tuple[PortfolioHolding, ...],
    api_key: str,
) -> FilingSnapshot:
    cache = SQLiteCache(paths.cache_db)
    corp_map = _load_live_or_fixture_corp_codes(paths, cache, api_key)
    filings: List[FilingItem] = []
    missing = []
    for holding in holdings:
        ticker = holding.ticker
        corp = corp_map.get(ticker)
        if corp is None:
            missing.append("OpenDART corp_code 매핑 누락: %s" % ticker)
            continue
        raw_text = _cached_or_fetch_list(cache, corp.corp_code, api_key)
        if raw_text is None:
            missing.append("OpenDART 공시 목록 수집 실패: %s" % ticker)
            continue
        try:
            payload = json.loads(raw_text)
        except json.JSONDecodeError:
            missing.append("OpenDART JSON 파싱 실패: %s" % ticker)
            continue
        status = str(payload.get("status", "000"))
        if status == "013":
            continue
        if status != "000":
            missing.append("OpenDART 오류 %s: %s" % (status, payload.get("message", "")))
            continue
        filings.extend(parse_dart_list_payload(ticker, corp, payload))

    return FilingSnapshot(
        as_of=utc_now().isoformat(),
        source=DART_SOURCE,
        filings=tuple(filings),
        missing_data=tuple(missing),
    )


def _load_live_or_fixture_corp_codes(
    paths: ProjectPaths, cache: SQLiteCache, api_key: str
) -> Dict[str, DartCorp]:
    raw_xml = _cached_or_fetch_corp_codes(cache, api_key)
    if raw_xml is None:
        return load_dart_corp_codes(paths.dart_corp_codes_xml)
    return _parse_corp_codes_xml(raw_xml)


def _cached_or_fetch_corp_codes(cache: SQLiteCache, api_key: str) -> Optional[str]:
    cache_key = "corp_codes"
    cached = cache.get_text(DART_SOURCE, cache_key)
    if cached is not None and cached.status == "ok":
        return cached.raw_text

    url = "https://opendart.fss.or.kr/api/corpCode.xml?%s" % urlencode({"crtfc_key": api_key})
    try:
        raw_xml = _fetch_corp_code_xml(url)
    except (HTTPError, URLError, TimeoutError, zipfile.BadZipFile):
        cache.store_text(
            source=DART_SOURCE,
            cache_key=cache_key,
            raw_text="",
            fetched_at=utc_now().isoformat(),
            status="error",
            missing_reason="OpenDART corpCode fetch failure",
            content_type="application/xml",
        )
        return None

    cache.store_text(
        source=DART_SOURCE,
        cache_key=cache_key,
        raw_text=raw_xml,
        fetched_at=utc_now().isoformat(),
        status="ok",
        content_type="application/xml",
    )
    return raw_xml


def _cached_or_fetch_list(
    cache: SQLiteCache,
    corp_code: str,
    api_key: str,
) -> Optional[str]:
    end_date = date.today()
    begin_date = end_date - timedelta(days=365)
    begin_text = begin_date.strftime("%Y%m%d")
    end_text = end_date.strftime("%Y%m%d")
    cache_key = "list:%s:%s:%s" % (corp_code, begin_text, end_text)
    cached = cache.get_text(DART_SOURCE, cache_key)
    if cached is not None and cached.status == "ok":
        return cached.raw_text

    url = "https://opendart.fss.or.kr/api/list.json?%s" % urlencode(
        {
            "crtfc_key": api_key,
            "corp_code": corp_code,
            "bgn_de": begin_text,
            "end_de": end_text,
            "page_count": "10",
        }
    )
    try:
        raw_text = _fetch_url(url)
    except (HTTPError, URLError, TimeoutError):
        cache.store_text(
            source=DART_SOURCE,
            cache_key=cache_key,
            raw_text="",
            fetched_at=utc_now().isoformat(),
            status="error",
            missing_reason="OpenDART list fetch failure",
        )
        return None

    cache.store_text(
        source=DART_SOURCE,
        cache_key=cache_key,
        raw_text=raw_text,
        fetched_at=utc_now().isoformat(),
        status="ok",
        content_type="application/json",
    )
    return raw_text


def _fetch_corp_code_xml(url: str) -> str:
    raw_bytes = _fetch_bytes(url)
    with zipfile.ZipFile(BytesIO(raw_bytes)) as archive, archive.open("CORPCODE.xml") as handle:
        return handle.read().decode("utf-8")


def _fetch_url(url: str) -> str:
    return _fetch_bytes(url).decode("utf-8")


def _fetch_bytes(url: str) -> bytes:
    request = Request(url, headers={"Accept": "application/json"})
    with urlopen(request, timeout=15) as response:  # nosec: public OpenDART endpoint
        return response.read()


def _parse_corp_codes_xml(raw_xml: str) -> Dict[str, DartCorp]:
    root = ElementTree.fromstring(raw_xml)
    result = {}
    for item in root.findall(".//list"):
        corp = DartCorp(
            corp_code=_node_text(item, "corp_code"),
            corp_name=_node_text(item, "corp_name"),
            stock_code=_node_text(item, "stock_code"),
        )
        if corp.stock_code and corp.corp_code:
            result[corp.stock_code] = corp
    return result


def _kr_holdings(holdings: Iterable[PortfolioHolding]) -> Tuple[PortfolioHolding, ...]:
    return tuple(holding for holding in holdings if holding.market.upper() == "KR")


def _node_text(item: ElementTree.Element, child_name: str) -> str:
    child = item.find(child_name)
    if child is None or child.text is None:
        return ""
    return child.text.strip()


def _format_dart_date(value: str) -> str:
    if len(value) == 8 and value.isdigit():
        return "%s-%s-%s" % (value[:4], value[4:6], value[6:8])
    return value


def _load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        return {}
    return payload
