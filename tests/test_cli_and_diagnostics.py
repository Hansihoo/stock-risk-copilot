from __future__ import annotations

import json
from pathlib import Path

from stockrisk.cli import main
from stockrisk.config import ProjectPaths
from stockrisk.verify.smoke_checks import validate_diagnostics
from tests.conftest import write_sample_project


def test_cli_end_to_end_generates_report_and_logs(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    assert main(["--root", str(tmp_path), "portfolio", "summary"]) == 0
    assert main(["--root", str(tmp_path), "events", "week"]) == 0
    assert (
        main(["--root", str(tmp_path), "events", "official", "--fixture", "--today", "2026-06-13"])
        == 0
    )
    assert main(["--root", str(tmp_path), "macro", "snapshot"]) == 0
    assert main(["--root", str(tmp_path), "report", "daily"]) == 0
    assert main(["--root", str(tmp_path), "context", "today"]) == 0
    assert main(["--root", str(tmp_path), "data", "health"]) == 0
    assert main(["--root", str(tmp_path), "dashboard", "build"]) == 0
    assert main(["--root", str(tmp_path), "alerts", "daily"]) == 0
    assert main(["--root", str(tmp_path), "sources", "status"]) == 0
    assert main(["--root", str(tmp_path), "etf", "exposure"]) == 0
    assert main(["--root", str(tmp_path), "filings", "sec", "--fixture"]) == 0
    assert main(["--root", str(tmp_path), "filings", "dart", "--fixture"]) == 0
    assert main(["--root", str(tmp_path), "macro", "fred", "--fixture"]) == 0
    assert (
        main(
            [
                "--root",
                str(tmp_path),
                "prices",
                "snapshot",
                "--fixture",
                "--budget-krw",
                "1000000",
            ]
        )
        == 0
    )

    paths = ProjectPaths.from_root(tmp_path)
    assert paths.daily_report_md.exists()
    assert paths.dashboard_html.exists()
    assert paths.alerts_report_md.exists()
    assert paths.readable_log.exists()
    assert paths.event_log.exists()
    assert paths.cache_db.exists()

    records = [
        json.loads(line)
        for line in paths.event_log.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert any(record["event"] == "run_completed" for record in records)

    paths.verification_report_md.write_text(
        "# Verification Report\n\n- Overall Result: **PASS**\n", encoding="utf-8"
    )
    assert validate_diagnostics(paths) == []


def test_cli_invalid_portfolio_returns_error(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "portfolio.csv").write_text(
        "ticker,name,weight\nNVDA,NVIDIA,100\n", encoding="utf-8"
    )
    assert main(["--root", str(tmp_path), "portfolio", "summary"]) == 2
