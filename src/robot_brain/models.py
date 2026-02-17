"""Shared domain models for Robot Brain."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any


class IntentType(str, Enum):
    SMALLTALK = "SMALLTALK"
    ROBOT_ACTION = "ROBOT_ACTION"
    MIXED = "MIXED"
    UNSUPPORTED = "UNSUPPORTED"


@dataclass(slots=True)
class TurnContext:
    session_id: str
    turn_id: str
    user_input: str
    timestamp_utc: str = field(
        default_factory=lambda: datetime.now(UTC).isoformat(timespec="milliseconds")
    )


@dataclass(slots=True)
class PromptRef:
    prompt_id: str
    version: str
    sha256: str


@dataclass(slots=True)
class LLMUsage:
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None


@dataclass(slots=True)
class LLMResponse:
    text: str
    model: str
    usage: LLMUsage = field(default_factory=LLMUsage)
    raw: dict[str, Any] | None = None


@dataclass(slots=True)
class ClassificationResult:
    intent: IntentType
    reasoning_summary: str
    confidence: float = 1.0


@dataclass(slots=True)
class ValidationOutcome:
    is_valid: bool
    errors: list[str] = field(default_factory=list)


@dataclass(slots=True)
class ExecutionStepResult:
    command: dict[str, Any]
    status: str
    detail: str


@dataclass(slots=True)
class ExecutionOutcome:
    executed: bool
    dry_run: bool
    steps: list[ExecutionStepResult] = field(default_factory=list)


@dataclass(slots=True)
class ToolCallRecord:
    tool_type: str
    name: str
    status: str
    summary: str = ""
    details: dict[str, Any] = field(default_factory=dict)


def model_to_dict(model: Any) -> dict[str, Any]:
    """Convert dataclass model instances into JSON-serializable dictionaries."""
    return asdict(model)
