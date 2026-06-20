from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from stockrisk.config import ProjectPaths
from stockrisk.env import get_env_value
from stockrisk.io.sqlite_cache import SQLiteCache
from stockrisk.logging_setup import utc_now
from stockrisk.models.fred import FredObservation, FredSeries, FredSnapshot
from stockrisk.models.market import MarketIndicator, MarketSnapshot

FRED_SOURCE = "fred"
FRED_API_KEY_ENV = "FRED_API_KEY"
DEFAULT_SERIES = ("DGS10", "FEDFUNDS", "CPIAUCSL", "UNRATE")

SERIES_META = {
    "DGS10": {
        "name": "미국 10년물 금리",
        "unit": "%",
        "check_item": "미국 10년물 금리가 추가 상승하는지",
        "summary": "장기 금리는 성장주와 고밸류에이션 종목의 할인율 부담과 연결됩니다.",
    },
    "FEDFUNDS": {
        "name": "미국 기준금리",
        "unit": "%",
        "check_item": "연준 정책금리 경로",
        "summary": "정책금리가 높은 구간에서는 위험자산 선호가 약해질 수 있습니다.",
    },
    "CPIAUCSL": {
        "name": "미국 CPI 지수",
        "unit": "index",
        "check_item": "CPI 상승세 둔화 여부",
        "summary": "물가 상승세가 유지되면 금리 인하 기대가 약해질 수 있습니다.",
    },
    "UNRATE": {
        "name": "미국 실업률",
        "unit": "%",
        "check_item": "고용 둔화 속도",
        "summary": "실업률 변화는 경기 둔화와 금리 기대를 함께 흔들 수 있습니다.",
    },
}


def collect_fred_snapshot(
    paths: ProjectPaths,
    env: Mapping[str, str] = os.environ,
    series_ids: Iterable[str] = DEFAULT_SERIES,
    use_fixture: bool = False,
    live: bool = False,
    limit: int = 8,
) -> FredSnapshot:
    requested = tuple(series_ids)
    if use_fixture:
        return _collect_from_fixture(paths.fred_observations_json, requested)

    if not live:
        return FredSnapshot(
            as_of=utc_now().isoformat(),
            source=FRED_SOURCE,
            series=(),
            missing_data=(
                "FRED live 수집 미실행",
                "live 수집은 명시적으로 요청할 때만 실행",
            ),
        )

    api_key = get_env_value(env, FRED_API_KEY_ENV)
    if not api_key:
        return FredSnapshot(
            as_of=utc_now().isoformat(),
            source=FRED_SOURCE,
            series=(),
            missing_data=("FRED API key 미설정",),
        )

    return _collect_live(paths, requested, api_key, limit)


def parse_fred_series(
    series_id: str,
    payload: Mapping[str, Any],
    name: str = "",
    unit: str = "",
) -> FredSeries:
    observations = []
    for item in payload.get("observations", []):
        if not isinstance(item, Mapping):
            continue
        parsed = _parse_observation(series_id, item)
        if parsed is not None:
            observations.append(parsed)
    observations.sort(key=lambda item: item.date, reverse=True)
    meta = SERIES_META.get(series_id, {})
    return FredSeries(
        series_id=series_id,
        name=name or str(meta.get("name", series_id)),
        unit=unit or str(meta.get("unit", "")),
        observations=tuple(observations),
    )


def fred_snapshot_to_market_snapshot(snapshot: FredSnapshot) -> MarketSnapshot:
    indicators: List[MarketIndicator] = []
    missing = list(snapshot.missing_data)
    for series in snapshot.series:
        indicator = _series_to_indicator(series)
        if indicator is None:
            missing.append("FRED 관측치 부족: %s" % series.series_id)
            continue
        indicators.append(indicator)
    return MarketSnapshot(
        as_of=snapshot.as_of,
        indicators=tuple(indicators),
        missing_data=tuple(missing),
    )


def _collect_from_fixture(path: Path, requested: Tuple[str, ...]) -> FredSnapshot:
    if not path.exists():
        return FredSnapshot(
            as_of=utc_now().isoformat(),
            source=FRED_SOURCE,
            series=(),
            missing_data=("FRED fixture 없음",),
            fallback=True,
        )
    payload = _load_json(path)
    series_payload = payload.get("series", {})
    if not isinstance(series_payload, Mapping):
        return FredSnapshot(
            as_of=str(payload.get("as_of", "")),
            source=FRED_SOURCE,
            series=(),
            missing_data=("FRED fixture 형식 오류",),
            fallback=True,
        )

    series = []
    missing = []
    for series_id in requested:
        item = series_payload.get(series_id)
        if not isinstance(item, Mapping):
            missing.append("FRED fixture 누락: %s" % series_id)
            continue
        meta = SERIES_META.get(series_id, {})
        series.append(
            parse_fred_series(
                series_id=series_id,
                payload=item,
                name=str(item.get("name", meta.get("name", series_id))),
                unit=str(item.get("unit", meta.get("unit", ""))),
            )
        )

    return FredSnapshot(
        as_of=str(payload.get("as_of", utc_now().isoformat())),
        source=FRED_SOURCE,
        series=tuple(series),
        missing_data=tuple(missing),
        fallback=True,
    )


def _collect_live(
    paths: ProjectPaths, requested: Tuple[str, ...], api_key: str, limit: int
) -> FredSnapshot:
    cache = SQLiteCache(paths.cache_db)
    series = []
    missing = []
    for series_id in requested:
        cache_key = "series_observations:%s:limit:%s" % (series_id, limit)
        raw_text = _cached_or_fetch(cache, cache_key, series_id, api_key, limit)
        if raw_text is None:
            missing.append("FRED 수집 실패: %s" % series_id)
            continue
        try:
            payload = json.loads(raw_text)
        except json.JSONDecodeError:
            missing.append("FRED JSON 파싱 실패: %s" % series_id)
            continue
        series.append(parse_fred_series(series_id, payload))

    return FredSnapshot(
        as_of=utc_now().isoformat(),
        source=FRED_SOURCE,
        series=tuple(series),
        missing_data=tuple(missing),
    )


def _cached_or_fetch(
    cache: SQLiteCache,
    cache_key: str,
    series_id: str,
    api_key: str,
    limit: int,
) -> Optional[str]:
    cached = cache.get_text(FRED_SOURCE, cache_key)
    if cached is not None and cached.status == "ok":
        return cached.raw_text

    url = _fred_observations_url(series_id, api_key, limit)
    try:
        raw_text = _fetch_url(url)
    except (HTTPError, URLError, TimeoutError):
        cache.store_text(
            source=FRED_SOURCE,
            cache_key=cache_key,
            raw_text="",
            fetched_at=utc_now().isoformat(),
            status="error",
            missing_reason="FRED network failure",
        )
        return None

    cache.store_text(
        source=FRED_SOURCE,
        cache_key=cache_key,
        raw_text=raw_text,
        fetched_at=utc_now().isoformat(),
        status="ok",
        content_type="application/json",
    )
    return raw_text


def _fred_observations_url(series_id: str, api_key: str, limit: int) -> str:
    params = urlencode(
        {
            "series_id": series_id,
            "api_key": api_key,
            "file_type": "json",
            "sort_order": "desc",
            "limit": str(limit),
        }
    )
    return "https://api.stlouisfed.org/fred/series/observations?%s" % params


def _fetch_url(url: str) -> str:
    request = Request(url, headers={"Accept": "application/json"})
    with urlopen(request, timeout=15) as response:  # nosec: public FRED endpoint
        return response.read().decode("utf-8")


def _parse_observation(series_id: str, item: Mapping[str, Any]) -> Optional[FredObservation]:
    raw_value = str(item.get("value", "")).strip()
    if raw_value in {"", "."}:
        return None
    try:
        value = float(raw_value)
    except ValueError:
        return None
    return FredObservation(series_id=series_id, date=str(item.get("date", "")), value=value)


def _series_to_indicator(series: FredSeries) -> Optional[MarketIndicator]:
    if len(series.observations) < 2:
        return None
    latest = series.observations[0]
    previous = series.observations[1]
    meta = SERIES_META.get(series.series_id, {})
    return MarketIndicator(
        name=series.name,
        value=latest.value,
        previous=previous.value,
        unit=series.unit,
        risk_signal=_risk_signal(series.series_id, latest.value, previous.value),
        summary=str(meta.get("summary", "")),
        check_item=str(meta.get("check_item", "%s 확인" % series.name)),
    )


def _risk_signal(series_id: str, value: float, previous: float) -> str:
    delta = value - previous
    if series_id == "DGS10":
        if value >= 4.75 or delta >= 0.25:
            return "high"
        if value >= 4.3 or delta >= 0.15:
            return "elevated"
    if series_id == "FEDFUNDS":
        if value >= 5.0:
            return "high"
        if value >= 4.5:
            return "elevated"
    if series_id == "CPIAUCSL":
        if delta >= 0.8:
            return "high"
        if delta > 0:
            return "elevated"
    if series_id == "UNRATE":
        if delta >= 0.4:
            return "high"
        if delta >= 0.2:
            return "elevated"
    return "low"


def _load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        return {}
    return payload
