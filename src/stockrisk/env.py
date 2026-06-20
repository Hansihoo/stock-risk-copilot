from __future__ import annotations

import os
from typing import Mapping, Optional


def get_env_value(env: Mapping[str, str], name: str) -> str:
    value = env.get(name, "").strip()
    if value:
        return value
    if env is not os.environ:
        return ""
    return _get_windows_user_env(name)


def _get_windows_user_env(name: str) -> str:
    if os.name != "nt":
        return ""
    try:
        import winreg
    except ImportError:
        return ""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            value, _value_type = winreg.QueryValueEx(key, name)
    except OSError:
        return ""
    return str(value).strip()


def get_optional_env_value(env: Mapping[str, str], name: str) -> Optional[str]:
    value = get_env_value(env, name)
    return value or None
