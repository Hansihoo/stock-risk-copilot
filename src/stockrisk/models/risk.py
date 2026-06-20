from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class RiskFactor:
    source: str
    title: str
    detail: str
    score: float
    severity: str
    tags: Tuple[str, ...] = ()
    affected_tickers: Tuple[str, ...] = ()
    check_items: Tuple[str, ...] = ()


@dataclass(frozen=True)
class RiskAssessment:
    source: str
    score: float
    factors: Tuple[RiskFactor, ...]
    missing_data: Tuple[str, ...] = ()


@dataclass(frozen=True)
class RiskBreakdown:
    total_score: float
    grade: str
    contributions: Dict[str, float]
    factors: Tuple[RiskFactor, ...]
    affected_tickers: Tuple[str, ...]
    missing_data: Tuple[str, ...]


def clamp_score(score: float) -> float:
    return round(max(0.0, min(100.0, score)), 2)


def severity_from_score(score: float) -> str:
    if score >= 25:
        return "높음"
    if score >= 12:
        return "중간"
    return "낮음"


def grade_from_score(score: float) -> str:
    if score <= 30:
        return "낮음"
    if score <= 60:
        return "중간"
    if score <= 80:
        return "높음"
    return "매우 높음"
