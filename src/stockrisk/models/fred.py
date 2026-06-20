from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class FredObservation:
    series_id: str
    date: str
    value: float


@dataclass(frozen=True)
class FredSeries:
    series_id: str
    name: str
    unit: str
    observations: Tuple[FredObservation, ...]


@dataclass(frozen=True)
class FredSnapshot:
    as_of: str
    source: str
    series: Tuple[FredSeries, ...]
    missing_data: Tuple[str, ...] = ()
    fallback: bool = False
