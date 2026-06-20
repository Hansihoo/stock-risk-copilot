from __future__ import annotations

import argparse
from pathlib import Path
from typing import Iterable, List, Optional

REQUIRED_SECTIONS = [
    "## 오늘 포트폴리오 위험도",
    "## 데이터 신뢰도",
    "## 핵심 이유",
    "## 영향을 받을 수 있는 보유 종목",
    "## ETF 숨은 노출",
    "## 초보자용 설명",
    "## 사실 / 해석 / 추정 / 모르는 것",
    "## 오늘 확인할 것",
    "## 부족한 데이터",
    "## 수집 실패 알림",
    "## 근거 데이터",
]

FORBIDDEN_PHRASES = [
    "지금 사라",
    "지금 팔아라",
    "무조건 오른다",
    "무조건 내린다",
    "매수 추천",
    "매도 추천",
]


def validate_report_text(text: str) -> List[str]:
    issues: List[str] = []
    for section in REQUIRED_SECTIONS:
        if section not in text:
            issues.append("missing_section: %s" % section)
    lowered = text.lower()
    for phrase in FORBIDDEN_PHRASES:
        if phrase.lower() in lowered:
            issues.append("forbidden_phrase: %s" % phrase)
    return issues


def validate_report_file(path: Path) -> List[str]:
    if not path.exists():
        return ["report_missing: %s" % path]
    return validate_report_text(path.read_text(encoding="utf-8"))


def main(argv: Optional[Iterable[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Validate a generated stock risk report.")
    parser.add_argument("report", type=Path)
    args = parser.parse_args(list(argv) if argv is not None else None)
    issues = validate_report_file(args.report)
    if issues:
        for issue in issues:
            print(issue)
        return 1
    print("report_checks: ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
