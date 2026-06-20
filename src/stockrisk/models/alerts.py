from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class BeginnerAlert:
    level: str
    title: str
    detail: str
    check_items: Tuple[str, ...] = ()
    tags: Tuple[str, ...] = ()
