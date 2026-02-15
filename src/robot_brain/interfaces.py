"""Core interfaces for dependency injection."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from robot_brain.models import ExecutionOutcome
from robot_brain.models import LLMResponse


@runtime_checkable
class InputAdapter(Protocol):
    def read(self) -> str:
        """Read user input from an input source."""


@runtime_checkable
class OutputAdapter(Protocol):
    def write(self, message: str) -> None:
        """Write response text to an output sink."""


@runtime_checkable
class LLMProvider(Protocol):
    def complete(
        self,
        *,
        prompt: str,
        user_input: str,
        context: list[dict[str, str]],
        temperature: float,
    ) -> LLMResponse:
        """Run one completion call and return structured response."""


@runtime_checkable
class CommandExecutor(Protocol):
    def execute(self, commands: list[dict[str, Any]], dry_run: bool) -> ExecutionOutcome:
        """Execute validated commands and return per-step outcome."""


@runtime_checkable
class MemoryStore(Protocol):
    def add_user_message(self, content: str) -> None:
        """Append user message to memory."""

    def add_assistant_message(self, content: str) -> None:
        """Append assistant message to memory."""

    def get_context_window(self) -> list[dict[str, str]]:
        """Return messages as [{role, content}, ...]."""


@runtime_checkable
class AuditSink(Protocol):
    def write(self, record: dict[str, Any]) -> None:
        """Persist a decision record."""
