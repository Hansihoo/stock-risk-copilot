from __future__ import annotations

from stockrisk.collectors.status import build_source_statuses


def test_source_statuses_report_missing_keys() -> None:
    statuses = build_source_statuses(env={})
    by_name = {status.name: status for status in statuses}

    assert by_name["OpenDART"].available is False
    assert by_name["OpenDART"].status == "needs_key"
    assert by_name["SEC EDGAR"].required_env == ("STOCKRISK_SEC_USER_AGENT",)
    assert by_name["SEC EDGAR"].status == "needs_user_agent"
    assert by_name["Alpha Vantage"].status == "optional_missing"


def test_source_statuses_detect_present_keys() -> None:
    statuses = build_source_statuses(
        env={
            "OPENDART_API_KEY": "dart-key",
            "FRED_API_KEY": "fred-key",
            "STOCKRISK_SEC_USER_AGENT": "StockRiskCopilot contact@example.com",
        }
    )
    by_name = {status.name: status for status in statuses}

    assert by_name["OpenDART"].available is True
    assert by_name["FRED"].status == "ready"
    assert by_name["SEC EDGAR"].available is True
