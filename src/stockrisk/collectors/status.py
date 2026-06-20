from __future__ import annotations

import importlib.util
import os
from typing import Mapping, Tuple

from stockrisk.env import get_env_value
from stockrisk.models.collectors import SourceStatus


def build_source_statuses(env: Mapping[str, str] = os.environ) -> Tuple[SourceStatus, ...]:
    return (
        _env_status(
            name="OpenDART",
            purpose="한국 기업 신규 공시와 고유번호 수집",
            env_name="OPENDART_API_KEY",
            present_detail="OpenDART 인증키가 설정되어 한국 공시 수집을 켤 수 있습니다.",
            missing_detail="OpenDART 인증키가 없어 한국 공시 수집은 데이터 부족으로 처리합니다.",
            next_step="OpenDART 인증키를 발급받은 뒤 OPENDART_API_KEY 환경변수에 넣으세요.",
            env=env,
        ),
        _env_status(
            name="SEC EDGAR",
            purpose="미국 기업 신규 filing과 XBRL facts 수집",
            env_name="STOCKRISK_SEC_USER_AGENT",
            present_detail="SEC 요청용 User-Agent가 설정되어 EDGAR 수집을 켤 수 있습니다.",
            missing_detail="SEC는 API 키가 필요 없지만 User-Agent가 없어 수집을 보류합니다.",
            next_step="예: STOCKRISK_SEC_USER_AGENT='StockRiskCopilot contact@example.com'",
            env=env,
            missing_status="needs_user_agent",
        ),
        _env_status(
            name="FRED",
            purpose="금리, CPI, 실업률 등 거시 지표 수집",
            env_name="FRED_API_KEY",
            present_detail="FRED API key가 설정되어 거시 지표 수집을 켤 수 있습니다.",
            missing_detail=(
                "FRED API key가 없어 거시 지표는 fixture 또는 데이터 부족으로 처리합니다."
            ),
            next_step="FRED 계정에서 API key를 발급받은 뒤 FRED_API_KEY 환경변수에 넣으세요.",
            env=env,
        ),
        _optional_package_status(
            name="FinanceDataReader",
            purpose="일별 가격, 지수, 환율, VIX 수집",
            package_name="FinanceDataReader",
            install_hint="pip install finance-datareader",
        ),
        _optional_package_status(
            name="pykrx",
            purpose="한국 시장 가격, 수급, 펀더멘털 확장 수집",
            package_name="pykrx",
            install_hint="pip install pykrx",
        ),
        _env_status(
            name="Alpha Vantage",
            purpose="뉴스, earnings, transcript 보조 호출",
            env_name="ALPHA_VANTAGE_API_KEY",
            present_detail="Alpha Vantage key가 설정되어 이벤트성 보조 호출에 사용할 수 있습니다.",
            missing_detail="Alpha Vantage key가 없어 보조 뉴스/실적 호출은 비활성입니다.",
            next_step="무료 한도가 작으므로 필요할 때만 ALPHA_VANTAGE_API_KEY를 설정하세요.",
            env=env,
            optional=True,
        ),
    )


def _env_status(
    name: str,
    purpose: str,
    env_name: str,
    present_detail: str,
    missing_detail: str,
    next_step: str,
    env: Mapping[str, str],
    optional: bool = False,
    missing_status: str = "needs_key",
) -> SourceStatus:
    value = get_env_value(env, env_name)
    available = bool(value)
    if available:
        status = "ready"
        detail = present_detail
    else:
        status = "optional_missing" if optional else missing_status
        detail = missing_detail
    return SourceStatus(
        name=name,
        purpose=purpose,
        available=available,
        status=status,
        detail=detail,
        next_step=next_step,
        required_env=(env_name,),
    )


def _optional_package_status(
    name: str, purpose: str, package_name: str, install_hint: str
) -> SourceStatus:
    available = importlib.util.find_spec(package_name) is not None
    return SourceStatus(
        name=name,
        purpose=purpose,
        available=available,
        status="ready" if available else "not_installed",
        detail=(
            "%s 패키지가 설치되어 있습니다." % name
            if available
            else "%s 패키지가 아직 설치되어 있지 않습니다." % name
        ),
        next_step="필요할 때 %s 로 설치하세요." % install_hint,
        required_env=(),
    )
