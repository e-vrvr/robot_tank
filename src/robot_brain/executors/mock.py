"""Mock command executor used in local MVP."""

from __future__ import annotations

from typing import Any

from robot_brain.models import ExecutionOutcome
from robot_brain.models import ExecutionStepResult
from robot_brain.planning import ExecutionPlan


class MockExecutor:
    def execute(self, commands: list[dict[str, Any]], dry_run: bool) -> ExecutionOutcome:
        steps: list[ExecutionStepResult] = []
        for command in commands:
            cmd_name = str(command.get("cmd", "UNKNOWN"))
            if dry_run:
                steps.append(
                    ExecutionStepResult(
                        command=command,
                        status="DRY_RUN",
                        detail=f"[dry-run] would execute {cmd_name}",
                    )
                )
            else:
                # Local MVP never touches hardware. Non-dry mode still simulates.
                steps.append(
                    ExecutionStepResult(
                        command=command,
                        status="SIMULATED",
                        detail=f"simulated execution of {cmd_name}",
                    )
                )
        return ExecutionOutcome(executed=True, dry_run=dry_run, steps=steps)

    def execute_plan(self, plan: ExecutionPlan, dry_run: bool) -> ExecutionOutcome:
        return self.execute(plan.commands, dry_run=dry_run)
