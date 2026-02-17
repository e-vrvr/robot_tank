"""Freenove tank placeholder executor (no hardware side effects)."""

from __future__ import annotations

import logging
from typing import Any

from robot_brain.executors.freenove_mapping import map_commands_to_freenove_operations
from robot_brain.models import ExecutionOutcome
from robot_brain.models import ExecutionStepResult
from robot_brain.planning import ExecutionPlan


class FreenovePlaceholderExecutor:
    def __init__(
        self,
        *,
        pin_profile: str,
        pwm_min: float,
        pwm_max: float,
        logger: logging.Logger | None = None,
    ) -> None:
        self.pin_profile = pin_profile
        self.pwm_min = pwm_min
        self.pwm_max = pwm_max
        self.logger = logger

    def execute(self, commands: list[dict[str, Any]], dry_run: bool) -> ExecutionOutcome:
        self._log(
            "freenove_commands_arrived",
            {"pin_profile": self.pin_profile, "command_count": len(commands), "commands": commands},
        )
        operations = map_commands_to_freenove_operations(
            commands,
            pwm_min=self.pwm_min,
            pwm_max=self.pwm_max,
        )
        self._log(
            "freenove_operations_planned",
            {"pin_profile": self.pin_profile, "operation_count": len(operations), "operations": operations},
        )

        steps: list[ExecutionStepResult] = []
        status = "DRY_RUN" if dry_run else "PLACEHOLDER_SIMULATION"
        for operation in operations:
            steps.append(
                ExecutionStepResult(
                    command=operation,
                    status=status,
                    detail=f"[freenove:{self.pin_profile}] planned {operation['op']}",
                )
            )
        return ExecutionOutcome(executed=True, dry_run=dry_run, steps=steps)

    def execute_plan(self, plan: ExecutionPlan, dry_run: bool) -> ExecutionOutcome:
        return self.execute(plan.commands, dry_run=dry_run)

    def _log(self, event: str, details: dict[str, Any]) -> None:
        if self.logger is None:
            return
        self.logger.info(
            "Freenove placeholder executor event.",
            extra={"event": event, "details": details},
        )
