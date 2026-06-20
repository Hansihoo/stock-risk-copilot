from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Tuple


@dataclass(frozen=True)
class EventItem:
    date: date
    name: str
    category: str
    region: str
    importance: str
    summary: str
    affected_themes: Tuple[str, ...]
    affected_sectors: Tuple[str, ...]
    check_items: Tuple[str, ...]


@dataclass(frozen=True)
class EventCalendar:
    as_of: str
    events: Tuple[EventItem, ...]
    missing_data: Tuple[str, ...] = ()
