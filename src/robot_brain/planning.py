"""Execution plan models and builders."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class ExecutionPlan:
    capability_id: str
    schema_version: str
    assistant_message: str
    commands: list[dict[str, Any]]


def build_execution_plan(payload: dict[str, Any]) -> ExecutionPlan:
    commands = payload.get("commands", [])
    if not isinstance(commands, list):
        raise ValueError("Payload commands must be a list.")
    return ExecutionPlan(
        capability_id=str(payload.get("type", "COMMAND_LIST")),
        schema_version=str(payload.get("schema_version", "1.0")),
        assistant_message=str(payload.get("assistant_message", "")).strip(),
        commands=commands,
    )
