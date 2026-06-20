from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Tuple

from stockrisk.config import ProjectPaths
from stockrisk.logging_setup import utc_now
from stockrisk.models.events import EventCalendar, EventItem

CALENDAR_SOURCE = "official_calendar"


def collect_official_calendar(
    paths: ProjectPaths,
    today: date,
    horizon_days: int = 7,
    use_fixture: bool = False,
    live: bool = False,
) -> EventCalendar:
    if use_fixture:
        return _collect_from_fixture(paths.official_calendar_json, today, horizon_days)

    if not live:
        return EventCalendar(
            as_of=utc_now().isoformat(),
            events=(),
            missing_data=(
                "공식 일정 live 수집 미실행",
                "live 수집은 명시적으로 요청할 때만 실행",
            ),
        )

    return EventCalendar(
        as_of=utc_now().isoformat(),
        events=(),
        missing_data=("공식 일정 live 수집 미구현",),
    )


def parse_official_calendar_payload(
    payload: Mapping[str, Any], today: date, horizon_days: int = 7
) -> Tuple[EventItem, ...]:
    events = []
    for item in payload.get("events", []):
        if not isinstance(item, Mapping):
            continue
        event = _parse_event(item)
        if event is None:
            continue
        if _within_horizon(event.date, today, horizon_days):
            events.append(event)
    return tuple(sorted(events, key=lambda item: (item.date, item.name)))


def _collect_from_fixture(path: Path, today: date, horizon_days: int) -> EventCalendar:
    if not path.exists():
        return EventCalendar(
            as_of=utc_now().isoformat(),
            events=(),
            missing_data=("공식 일정 fixture 없음",),
        )
    payload = _load_json(path)
    return EventCalendar(
        as_of=str(payload.get("as_of", utc_now().isoformat())),
        events=parse_official_calendar_payload(payload, today, horizon_days),
        missing_data=tuple(str(item) for item in payload.get("missing", [])),
    )


def _parse_event(item: Mapping[str, Any]) -> Optional[EventItem]:
    try:
        event_date = date.fromisoformat(str(item["date"]))
    except (KeyError, ValueError):
        return None

    return EventItem(
        date=event_date,
        name=str(item.get("name", "공식 일정")),
        category=str(item.get("category", "macro")),
        region=str(item.get("region", "US")),
        importance=str(item.get("importance", "medium")),
        summary=str(item.get("summary", "")),
        affected_themes=tuple(str(value) for value in item.get("affected_themes", [])),
        affected_sectors=tuple(str(value) for value in item.get("affected_sectors", [])),
        check_items=tuple(str(value) for value in item.get("check_items", [])),
    )


def _within_horizon(event_date: date, today: date, horizon_days: int) -> bool:
    return today <= event_date <= today + timedelta(days=horizon_days)


def _load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        return {}
    return payload
