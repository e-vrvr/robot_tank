"""Structured JSON logging utilities."""

from __future__ import annotations

import json
import logging
from datetime import UTC
from datetime import datetime
from typing import Any


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp_utc": datetime.now(UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        event = getattr(record, "event", None)
        if event:
            payload["event"] = event
        session_id = getattr(record, "session_id", None)
        if session_id:
            payload["session_id"] = session_id
        turn_id = getattr(record, "turn_id", None)
        if turn_id:
            payload["turn_id"] = turn_id
        details = getattr(record, "details", None)
        if isinstance(details, dict):
            payload.update(details)
        return json.dumps(payload, ensure_ascii=True)


def build_json_logger(name: str = "robot_brain") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    return logger


def log_event(
    logger: logging.Logger,
    *,
    event: str,
    session_id: str,
    turn_id: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> None:
    logger.info(
        message,
        extra={
            "event": event,
            "session_id": session_id,
            "turn_id": turn_id,
            "details": details or {},
        },
    )
