from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from telemetry.tracing import current_span_context

LOGGER_NAME = "sorting_experiments"
_RESERVED_FIELDS = set(
    logging.makeLogRecord({}).__dict__.keys()
) | {"asctime", "message"}


class TraceContextFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        span_context = current_span_context()
        if span_context and span_context.is_valid:
            record.trace_id = format(span_context.trace_id, "032x")
            record.span_id = format(span_context.span_id, "016x")
        else:
            record.trace_id = None
            record.span_id = None
        return True


class JsonLineFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        for key, value in record.__dict__.items():
            if key.startswith("_") or key in _RESERVED_FIELDS:
                continue
            payload[key] = value

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, ensure_ascii=False, default=str)


def setup_logging(log_dir: Path, level: str = "INFO") -> logging.Logger:
    log_dir.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(level.upper())
    logger.propagate = False
    logger.handlers.clear()
    logger.filters.clear()

    trace_filter = TraceContextFilter()
    logger.addFilter(trace_filter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(level.upper())
    console_handler.setFormatter(
        logging.Formatter(
            "%(asctime)s | %(levelname)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )

    file_handler = logging.FileHandler(
        log_dir / "experiments.jsonl",
        encoding="utf-8",
    )
    file_handler.setLevel(level.upper())
    file_handler.setFormatter(JsonLineFormatter())

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    return logger
