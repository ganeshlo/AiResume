"""Generic utilities (logging, hashing, etc.)."""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timezone
from typing import Any


class JSONLogFormatter(logging.Formatter):
    """Minimal JSON log formatter (no extra deps).

    For richer pipelines swap in `python-json-logger` or `structlog`.
    """

    DEFAULT_KEYS = {
        "name", "msg", "args", "levelname", "levelno", "pathname", "filename",
        "module", "exc_info", "exc_text", "stack_info", "lineno", "funcName",
        "created", "msecs", "relativeCreated", "thread", "threadName",
        "processName", "process", "message", "asctime", "taskName",
    }

    def format(self, record: logging.LogRecord) -> str:
        base: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        # Bring through any extra kwargs supplied via `extra={...}`
        for key, value in record.__dict__.items():
            if key not in self.DEFAULT_KEYS and not key.startswith("_"):
                base[key] = value

        if record.exc_info:
            base["exception"] = self.formatException(record.exc_info)
        return json.dumps(base, default=str)


def sha256_hex(data: str | bytes) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()
