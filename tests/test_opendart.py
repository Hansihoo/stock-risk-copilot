from __future__ import annotations

from datetime import date
from pathlib import Path

from stockrisk.collectors import opendart
from stockrisk.collectors.opendart import (
    DartCorp,
    collect_dart_filings,
    load_dart_corp_codes,
)
from stockrisk.config import ProjectPaths
from stockrisk.io.portfolio_reader import read_portfolio
from stockrisk.risk.filing_risk import calculate_filing_risk
from tests.conftest import write_sample_project


def test_load_dart_corp_codes_from_xml(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    paths = ProjectPaths.from_root(tmp_path)

    corp_map = load_dart_corp_codes(paths.dart_corp_codes_xml)

    assert corp_map["005930"].corp_code == "00126380"
    assert corp_map["000660"].corp_name == "SK하이닉스"


def test_collect_dart_filings_from_fixture(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    paths = ProjectPaths.from_root(tmp_path)
    portfolio = read_portfolio(paths.portfolio_csv)

    snapshot = collect_dart_filings(paths, portfolio, use_fixture=True)

    assert snapshot.fallback is True
    assert {filing.ticker for filing in snapshot.filings} == {"005930", "000660"}
    assert any("주요사항보고서" in filing.form_type for filing in snapshot.filings)


def test_collect_dart_without_live_marks_missing(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    paths = ProjectPaths.from_root(tmp_path)
    portfolio = read_portfolio(paths.portfolio_csv)

    snapshot = collect_dart_filings(paths, portfolio, env={}, use_fixture=False, live=False)

    assert snapshot.filings == ()
    assert "OpenDART live 수집 미실행" in snapshot.missing_data


def test_dart_filing_risk_scores_recent_filings(tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    paths = ProjectPaths.from_root(tmp_path)
    portfolio = read_portfolio(paths.portfolio_csv)
    snapshot = collect_dart_filings(paths, portfolio, use_fixture=True)

    assessment = calculate_filing_risk(snapshot, today=date(2026, 6, 13))

    assert assessment.score > 0
    assert any("삼성전자" in factor.title for factor in assessment.factors)
    assert "005930" in {
        ticker for factor in assessment.factors for ticker in factor.affected_tickers
    }


def test_dart_live_treats_no_data_as_empty_result(monkeypatch, tmp_path: Path) -> None:
    write_sample_project(tmp_path)
    paths = ProjectPaths.from_root(tmp_path)
    portfolio = read_portfolio(paths.portfolio_csv)

    monkeypatch.setattr(
        opendart,
        "_load_live_or_fixture_corp_codes",
        lambda paths, cache, api_key: {
            "005930": DartCorp("00126380", "삼성전자", "005930"),
            "000660": DartCorp("00164779", "SK하이닉스", "000660"),
        },
    )
    monkeypatch.setattr(
        opendart,
        "_cached_or_fetch_list",
        lambda cache, corp_code, api_key: '{"status":"013","message":"조회된 데이타가 없습니다."}',
    )

    snapshot = collect_dart_filings(
        paths,
        portfolio,
        env={"OPENDART_API_KEY": "key"},
        live=True,
    )

    assert snapshot.filings == ()
    assert snapshot.missing_data == ()
