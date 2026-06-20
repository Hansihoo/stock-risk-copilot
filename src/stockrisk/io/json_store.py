from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any, Dict, List

from stockrisk.models.events import EventCalendar, EventItem
from stockrisk.models.market import MarketIndicator, MarketSnapshot


class DataFileError(ValueError):
    pass


def load_event_calendar(path: Path) -> EventCalendar:
    payload = _load_json_object(path)
    events = [
        EventItem(
            date=date.fromisoformat(str(item["date"])),
            name=str(item["name"]),
            category=str(item.get("category", "unknown")),
            region=str(item.get("region", "unknown")),
            importance=str(item.get("importance", "medium")),
            summary=str(item.get("summary", "")),
            affected_themes=tuple(str(value) for value in item.get("affected_themes", [])),
            affected_sectors=tuple(str(value) for value in item.get("affected_sectors", [])),
            check_items=tuple(str(value) for value in item.get("check_items", [])),
        )
        for item in _as_list(payload.get("events", []), "events")
    ]
    return EventCalendar(
        as_of=str(payload.get("as_of", "")),
        events=tuple(events),
        missing_data=tuple(str(value) for value in payload.get("missing", [])),
    )


def load_market_snapshot(path: Path) -> MarketSnapshot:
    payload = _load_json_object(path)
    indicators = [
        MarketIndicator(
            name=str(item["name"]),
            value=float(item["value"]),
            previous=float(item.get("previous", item["value"])),
            unit=str(item.get("unit", "")),
            risk_signal=str(item.get("risk_signal", "low")),
            summary=str(item.get("summary", "")),
            check_item=str(item.get("check_item", "")),
        )
        for item in _as_list(payload.get("indicators", []), "indicators")
    ]
    return MarketSnapshot(
        as_of=str(payload.get("as_of", "")),
        indicators=tuple(indicators),
        missing_data=tuple(str(value) for value in payload.get("missing", [])),
    )


def _load_json_object(path: Path) -> Dict[str, Any]:
    if not path.exists():
        raise DataFileError("data_missing: %s 파일이 없습니다." % path)
    try:
        with path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except json.JSONDecodeError as exc:
        raise DataFileError("data_invalid: %s JSON 형식이 잘못되었습니다." % path) from exc
    if not isinstance(payload, dict):
        raise DataFileError("data_invalid: %s 최상위 값은 객체여야 합니다." % path)
    return payload


def _as_list(value: Any, field_name: str) -> List[Dict[str, Any]]:
    if not isinstance(value, list):
        raise DataFileError("data_invalid: %s 값은 배열이어야 합니다." % field_name)
    result: List[Dict[str, Any]] = []
    for item in value:
        if not isinstance(item, dict):
            raise DataFileError("data_invalid: %s 배열 값은 객체여야 합니다." % field_name)
        result.append(item)
    return result
