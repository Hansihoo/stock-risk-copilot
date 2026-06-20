from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple


@dataclass(frozen=True)
class SourceStatus:
    name: str
    purpose: str
    available: bool
    status: str
    detail: str
    next_step: str
    required_env: Tuple[str, ...] = ()
    category: str = "external"
    priority: str = "medium"


@dataclass(frozen=True)
class CollectorMetadata:
    source: str
    cache_key: str
    fetched_at: str
    status: str
    data_timestamp: str = ""
    fallback: bool = False
    missing_reason: str = ""
    content_type: str = "application/json"


@dataclass(frozen=True)
class CollectorResult:
    metadata: CollectorMetadata
    payload: Optional[Dict[str, Any]]
    raw_text: str = ""


@dataclass(frozen=True)
class EvidenceRecord:
    source: str
    label: str
    status: str
    as_of: str
    item_count: int
    basis: str
    fallback: bool = False
    missing_data: Tuple[str, ...] = ()


@dataclass(frozen=True)
class DataQualityItem:
    source: str
    label: str
    status: str
    score: float
    weight: float
    reason: str
    as_of: str
    basis: str
    fallback: bool = False


@dataclass(frozen=True)
class DataQualityReport:
    score: float
    grade: str
    summary: str
    items: Tuple[DataQualityItem, ...]
