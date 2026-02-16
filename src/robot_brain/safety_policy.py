"""Safety policy checks applied after schema validation and before execution."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class SafetyPolicy:
    max_commands_per_turn: int = 10
    max_distance_cm: int = 200
    max_angle_deg: int = 360
    max_wait_ms: int = 60_000
    max_speed: float = 0.8


@dataclass(slots=True)
class SafetyOutcome:
    is_safe: bool
    errors: list[str] = field(default_factory=list)


def enforce_safety_policy(
    commands: list[dict[str, Any]], policy: SafetyPolicy | None = None
) -> SafetyOutcome:
    active = policy or SafetyPolicy()
    errors: list[str] = []

    if len(commands) > active.max_commands_per_turn:
        errors.append(
            f"Command count {len(commands)} exceeds max_commands_per_turn={active.max_commands_per_turn}."
        )

    for idx, command in enumerate(commands):
        cmd = str(command.get("cmd", ""))

        speed = command.get("speed")
        if isinstance(speed, (int, float)) and not isinstance(speed, bool):
            if float(speed) > active.max_speed:
                errors.append(
                    f"commands[{idx}].speed={float(speed)} exceeds max_speed={active.max_speed}."
                )

        if cmd == "MOVE":
            distance_cm = command.get("distance_cm")
            if isinstance(distance_cm, int) and not isinstance(distance_cm, bool):
                if distance_cm > active.max_distance_cm:
                    errors.append(
                        f"commands[{idx}].distance_cm={distance_cm} exceeds max_distance_cm={active.max_distance_cm}."
                    )

        if cmd == "TURN":
            angle_deg = command.get("angle_deg")
            if isinstance(angle_deg, int) and not isinstance(angle_deg, bool):
                if angle_deg > active.max_angle_deg:
                    errors.append(
                        f"commands[{idx}].angle_deg={angle_deg} exceeds max_angle_deg={active.max_angle_deg}."
                    )

        if cmd == "WAIT":
            duration_ms = command.get("duration_ms")
            if isinstance(duration_ms, int) and not isinstance(duration_ms, bool):
                if duration_ms > active.max_wait_ms:
                    errors.append(
                        f"commands[{idx}].duration_ms={duration_ms} exceeds max_wait_ms={active.max_wait_ms}."
                    )

    return SafetyOutcome(is_safe=not errors, errors=errors)
