"""Decision record models and audit sinks."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict
from dataclasses import dataclass
from dataclasses import field
from datetime import UTC
from datetime import datetime
from pathlib import Path
from typing import Any

from robot_brain.interfaces import AuditSink
from robot_brain.models import PromptRef


@dataclass(slots=True)
class DecisionRecord:
    timestamp_utc: str
    session_id: str
    turn_id: str
    user_input: str
    prompts: list[PromptRef] = field(default_factory=list)
    model: str = ""
    temperature: float = 0.0
    token_usage: dict[str, int | None] = field(default_factory=dict)
    classification_result: str = ""
    classification_confidence: float | None = None
    reasoning_summary: str = ""
    final_decision: str = ""
    produced_json: dict[str, Any] | None = None
    validation_outcome: dict[str, Any] = field(default_factory=dict)
    safety_outcome: dict[str, Any] = field(default_factory=dict)
    execution_guard: dict[str, Any] = field(default_factory=dict)
    execution_plan: dict[str, Any] = field(default_factory=dict)
    execution_outcome: dict[str, Any] = field(default_factory=dict)
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    hardware_target: dict[str, Any] = field(default_factory=dict)
    mapped_action_summary: list[str] = field(default_factory=list)
    assistant_message: str = ""
    error: str | None = None

    @classmethod
    def create(cls, *, session_id: str, turn_id: str, user_input: str) -> "DecisionRecord":
        return cls(
            timestamp_utc=datetime.now(UTC).isoformat(timespec="milliseconds"),
            session_id=session_id,
            turn_id=turn_id,
            user_input=user_input,
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class JsonlAuditSink(AuditSink):
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, record: dict[str, Any]) -> None:
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=True) + "\n")


class SQLiteAuditSink(AuditSink):
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS decision_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp_utc TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    turn_id TEXT NOT NULL,
                    record_json TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def write(self, record: dict[str, Any]) -> None:
        timestamp = str(record.get("timestamp_utc", ""))
        session_id = str(record.get("session_id", ""))
        turn_id = str(record.get("turn_id", ""))
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO decision_records (timestamp_utc, session_id, turn_id, record_json)
                VALUES (?, ?, ?, ?)
                """,
                (timestamp, session_id, turn_id, json.dumps(record, ensure_ascii=True)),
            )
            conn.commit()
