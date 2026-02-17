"""Replay service for auditable dry-run re-execution."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

from robot_brain.command_schema import validate_command_list_payload
from robot_brain.interfaces import CommandExecutor
from robot_brain.models import model_to_dict
from robot_brain.planning import build_execution_plan


@dataclass(slots=True)
class ReplayResult:
    found: bool
    turn_id: str
    message: str
    record: dict[str, Any] | None = None
    validation: dict[str, Any] | None = None
    execution_outcome: dict[str, Any] | None = None


class DecisionReplayService:
    def __init__(self, *, audit_jsonl_path: str | Path, executor: CommandExecutor) -> None:
        self.audit_jsonl_path = Path(audit_jsonl_path)
        self.executor = executor

    def replay_turn(self, turn_id: str) -> ReplayResult:
        record = self._find_record(turn_id)
        if record is None:
            return ReplayResult(
                found=False,
                turn_id=turn_id,
                message=f"No decision record found for turn_id={turn_id}.",
            )

        payload = record.get("produced_json")
        if not isinstance(payload, dict):
            return ReplayResult(
                found=True,
                turn_id=turn_id,
                message="Decision record has no command payload to replay.",
                record=record,
            )

        validation = validate_command_list_payload(payload)
        if not validation.is_valid:
            return ReplayResult(
                found=True,
                turn_id=turn_id,
                message="Stored payload is invalid under current schema; replay skipped.",
                record=record,
                validation=model_to_dict(validation),
            )

        plan = build_execution_plan(payload)
        execute_plan = getattr(self.executor, "execute_plan", None)
        if callable(execute_plan):
            outcome = execute_plan(plan, dry_run=True)
        else:
            outcome = self.executor.execute(plan.commands, dry_run=True)
        return ReplayResult(
            found=True,
            turn_id=turn_id,
            message="Replay executed in dry-run mode.",
            record=record,
            validation=model_to_dict(validation),
            execution_outcome=model_to_dict(outcome),
        )

    def _find_record(self, turn_id: str) -> dict[str, Any] | None:
        if not self.audit_jsonl_path.exists():
            return None
        matches: list[dict[str, Any]] = []
        for line in self.audit_jsonl_path.read_text(encoding="utf-8").splitlines():
            text = line.strip()
            if not text:
                continue
            try:
                payload = json.loads(text)
            except json.JSONDecodeError:
                continue
            if payload.get("turn_id") == turn_id:
                matches.append(payload)
        if not matches:
            return None
        return matches[-1]
