from __future__ import annotations

from typing import Iterable, Mapping

from stockrisk.models.collectors import DataQualityItem, DataQualityReport, EvidenceRecord

SOURCE_WEIGHTS: Mapping[str, float] = {
    "portfolio": 25.0,
    "prices": 20.0,
    "market": 15.0,
    "events": 15.0,
    "filings": 15.0,
    "news": 10.0,
}

STATUS_MULTIPLIERS: Mapping[str, float] = {
    "ok": 1.0,
    "fallback": 0.72,
    "partial": 0.55,
    "failed": 0.18,
    "not_collected": 0.0,
}


def calculate_data_quality(evidence_records: Iterable[EvidenceRecord]) -> DataQualityReport:
    items = tuple(_score_evidence(record) for record in evidence_records)
    total_weight = sum(item.weight for item in items)
    if total_weight <= 0:
        return DataQualityReport(
            score=0.0,
            grade="낮음",
            summary="평가할 데이터 근거가 없습니다.",
            items=(),
        )

    score = round(sum(item.score * item.weight for item in items) / total_weight, 2)
    grade = _grade(score)
    return DataQualityReport(
        score=score,
        grade=grade,
        summary=_summary(score, items),
        items=items,
    )


def _score_evidence(record: EvidenceRecord) -> DataQualityItem:
    weight = SOURCE_WEIGHTS.get(record.source, 5.0)
    multiplier = STATUS_MULTIPLIERS.get(record.status, 0.25)
    score = round(100.0 * multiplier, 2)
    return DataQualityItem(
        source=record.source,
        label=record.label,
        status=record.status,
        score=score,
        weight=weight,
        reason=_reason(record),
        as_of=record.as_of,
        basis=record.basis,
        fallback=record.fallback,
    )


def _reason(record: EvidenceRecord) -> str:
    if record.status == "ok":
        return "%s 데이터가 정상 수집되었습니다." % record.label
    if record.status == "fallback":
        return "%s 데이터는 fixture 또는 fallback 근거를 사용했습니다." % record.label
    if record.status == "partial":
        return "%s 데이터 일부가 부족합니다: %s" % (
            record.label,
            _first_missing(record),
        )
    if record.status == "failed":
        return "%s 데이터 수집이 실패했거나 실행되지 않았습니다: %s" % (
            record.label,
            _first_missing(record),
        )
    if record.status == "not_collected":
        return "%s 데이터는 아직 수집기에 연결되지 않았습니다." % record.label
    return "%s 데이터 상태를 추가 확인해야 합니다." % record.label


def _first_missing(record: EvidenceRecord) -> str:
    if record.missing_data:
        return record.missing_data[0]
    return "상세 사유 없음"


def _grade(score: float) -> str:
    if score >= 80:
        return "높음"
    if score >= 60:
        return "보통"
    if score >= 40:
        return "제한적"
    return "낮음"


def _summary(score: float, items: tuple[DataQualityItem, ...]) -> str:
    weak_items = tuple(item for item in items if item.score < 60)
    if score >= 80:
        return "오늘 리포트는 대부분의 핵심 근거가 정상 또는 보조 데이터로 확인됩니다."
    if score >= 60:
        return "오늘 리포트는 기본 판단이 가능하지만 일부 근거는 fallback 또는 부분 수집입니다."
    if weak_items:
        labels = ", ".join(item.label for item in weak_items[:3])
        return "오늘 리포트는 %s 근거가 약해 해석을 보수적으로 봐야 합니다." % labels
    return "오늘 리포트는 핵심 근거가 충분하지 않아 데이터 보강이 필요합니다."
