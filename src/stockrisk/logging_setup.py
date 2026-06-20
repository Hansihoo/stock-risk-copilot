from __future__ import annotations

import json
import traceback
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from stockrisk.config import ProjectPaths


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def new_run_id() -> str:
    return utc_now().strftime("%Y%m%dT%H%M%SZ")


def _json_safe(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    return value


@dataclass
class RunLogger:
    paths: ProjectPaths
    run_id: str

    @classmethod
    def create(cls, paths: ProjectPaths, run_id: Optional[str] = None) -> "RunLogger":
        paths.ensure_runtime_dirs()
        return cls(paths=paths, run_id=run_id or new_run_id())

    def event(self, event: str, status: str = "ok", **fields: Any) -> None:
        record: Dict[str, Any] = {
            "timestamp": utc_now().isoformat(),
            "run_id": self.run_id,
            "event": event,
            "status": status,
        }
        record.update({key: _json_safe(value) for key, value in fields.items()})
        self._append_json(record)
        self._append_readable(record)

    def exception(self, event: str, exc: BaseException, **fields: Any) -> None:
        self.event(
            event,
            status="error",
            error_type=exc.__class__.__name__,
            error_message=str(exc),
            traceback=traceback.format_exc(),
            **fields,
        )

    def _append_json(self, record: Dict[str, Any]) -> None:
        with self.paths.event_log.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")

    def _append_readable(self, record: Dict[str, Any]) -> None:
        fields = " ".join(
            "%s=%s" % (key, value)
            for key, value in record.items()
            if key not in {"timestamp", "run_id", "event", "status", "traceback"}
        )
        line = "[{timestamp}] {run_id} {status} {event} {fields}\n".format(
            timestamp=record["timestamp"],
            run_id=record["run_id"],
            status=record["status"],
            event=record["event"],
            fields=fields,
        )
        with self.paths.readable_log.open("a", encoding="utf-8") as handle:
            handle.write(line)
