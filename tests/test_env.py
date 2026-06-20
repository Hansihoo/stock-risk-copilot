from __future__ import annotations

import os

from stockrisk import env as stockrisk_env


def test_get_env_value_prefers_mapping_value(monkeypatch) -> None:
    monkeypatch.setattr(stockrisk_env, "_get_windows_user_env", lambda name: "user-value")

    assert stockrisk_env.get_env_value({"FRED_API_KEY": "mapping-value"}, "FRED_API_KEY") == (
        "mapping-value"
    )


def test_get_env_value_uses_user_env_for_process_env(monkeypatch) -> None:
    monkeypatch.delenv("FRED_API_KEY", raising=False)
    monkeypatch.setattr(stockrisk_env, "_get_windows_user_env", lambda name: "user-value")

    assert stockrisk_env.get_env_value(os.environ, "FRED_API_KEY") == "user-value"


def test_get_env_value_does_not_fallback_for_explicit_mapping(monkeypatch) -> None:
    monkeypatch.setattr(stockrisk_env, "_get_windows_user_env", lambda name: "user-value")

    assert stockrisk_env.get_env_value({}, "FRED_API_KEY") == ""
