from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Iterable, List, Optional

from stockrisk.config import ProjectPaths


def validate_diagnostics(paths: ProjectPaths) -> List[str]:
    issues: List[str] = []
    for path in [paths.readable_log, paths.event_log, paths.verification_report_md]:
        if not path.exists():
            issues.append("missing_file: %s" % path)

    if paths.event_log.exists():
        run_completed_seen = False
        with paths.event_log.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as exc:
                    issues.append("invalid_jsonl_line:%s:%s" % (line_number, exc))
                    continue
                for field in ["run_id", "event", "status"]:
                    if field not in record:
                        issues.append("missing_event_field:%s:%s" % (line_number, field))
                if record.get("event") == "run_completed":
                    run_completed_seen = True
        if not run_completed_seen:
            issues.append("missing_event: run_completed")
    return issues


def main(argv: Optional[Iterable[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Validate runtime diagnostics artifacts.")
    parser.add_argument("--root", type=Path, default=Path("."))
    args = parser.parse_args(list(argv) if argv is not None else None)
    paths = ProjectPaths.from_root(args.root)
    issues = validate_diagnostics(paths)
    if issues:
        for issue in issues:
            print(issue)
        return 1
    print("smoke_checks: ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
