"""Execution guardrails for cooldown and duplicate suppression."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import time
from typing import Any


@dataclass(slots=True)
class GuardDecision:
    is_allowed: bool
    reason: str = ""
    kind: str = "ALLOW"
    details: dict[str, Any] = field(default_factory=dict)


class ExecutionGuard:
    def __init__(
        self, *, min_action_interval_ms: int = 300, dedup_window_ms: int = 2_000
    ) -> None:
        self.min_action_interval_ms = min_action_interval_ms
        self.dedup_window_ms = dedup_window_ms
        self._last_action_ts_ms: int | None = None
        self._last_signature: str | None = None

    def evaluate(self, commands: list[dict[str, Any]]) -> GuardDecision:
        now_ms = int(time.monotonic() * 1000)
        signature = _signature(commands)

        if self._last_action_ts_ms is not None:
            elapsed = now_ms - self._last_action_ts_ms
            if elapsed < self.min_action_interval_ms:
                return GuardDecision(
                    is_allowed=False,
                    reason=(
                        f"Action cooldown active ({elapsed}ms elapsed, "
                        f"minimum {self.min_action_interval_ms}ms)."
                    ),
                    kind="COOLDOWN",
                    details={
                        "elapsed_ms": elapsed,
                        "minimum_ms": self.min_action_interval_ms,
                    },
                )

            if (
                self._last_signature == signature
                and elapsed < self.dedup_window_ms
            ):
                return GuardDecision(
                    is_allowed=False,
                    reason=(
                        f"Duplicate command sequence blocked within dedup window "
                        f"({elapsed}ms elapsed, window {self.dedup_window_ms}ms)."
                    ),
                    kind="DEDUP",
                    details={
                        "elapsed_ms": elapsed,
                        "window_ms": self.dedup_window_ms,
                    },
                )

        return GuardDecision(is_allowed=True)

    def mark_executed(self, commands: list[dict[str, Any]]) -> None:
        self._last_action_ts_ms = int(time.monotonic() * 1000)
        self._last_signature = _signature(commands)


def _signature(commands: list[dict[str, Any]]) -> str:
    return json.dumps(commands, sort_keys=True, separators=(",", ":"))
