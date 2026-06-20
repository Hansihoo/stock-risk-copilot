from __future__ import annotations

from stockrisk.models.collectors import EvidenceRecord
from stockrisk.risk.data_quality import calculate_data_quality


def test_data_quality_scores_evidence_statuses() -> None:
    report = calculate_data_quality(
        (
            EvidenceRecord(
                source="portfolio",
                label="포트폴리오",
                status="ok",
                as_of="current file",
                item_count=5,
                basis="data/portfolio.csv",
            ),
            EvidenceRecord(
                source="prices",
                label="가격/환율",
                status="fallback",
                as_of="2026-06-13",
                item_count=5,
                basis="fixture",
                fallback=True,
            ),
            EvidenceRecord(
                source="filings",
                label="미국 공시",
                status="failed",
                as_of="",
                item_count=0,
                basis="sec_edgar",
                missing_data=("SEC EDGAR live 수집 미실행",),
            ),
        )
    )

    assert report.score > 0
    assert report.grade in {"높음", "보통", "제한적", "낮음"}
    assert len(report.items) == 3
    assert report.items[0].score == 100
    assert report.items[1].score == 72
    assert report.items[2].score == 18
    assert "미국 공시" in report.summary or report.score >= 60
