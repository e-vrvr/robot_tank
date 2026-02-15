"""Command mapping from validated JSON commands to Freenove placeholder operations."""

from __future__ import annotations

from typing import Any


def map_commands_to_freenove_operations(
    commands: list[dict[str, Any]],
    *,
    pwm_min: float,
    pwm_max: float,
) -> list[dict[str, Any]]:
    """Map high-level commands to low-level placeholder operation intents."""
    operations: list[dict[str, Any]] = []
    for idx, command in enumerate(commands):
        cmd = str(command.get("cmd"))
        if cmd == "MOVE":
            operations.extend(_map_move(command, idx, pwm_min=pwm_min, pwm_max=pwm_max))
        elif cmd == "TURN":
            operations.extend(_map_turn(command, idx, pwm_min=pwm_min, pwm_max=pwm_max))
        elif cmd == "STOP":
            operations.extend(_map_stop(idx))
        elif cmd == "WAIT":
            operations.extend(_map_wait(command, idx))
        elif cmd == "SAY":
            operations.extend(_map_say(command, idx))
        else:
            raise ValueError(f"Unsupported command for Freenove mapping: {cmd}")
    return operations


def _map_move(
    command: dict[str, Any], index: int, *, pwm_min: float, pwm_max: float
) -> list[dict[str, Any]]:
    direction = str(command["direction"])
    distance_cm = int(command["distance_cm"])
    pwm_value = _scale_speed(float(command["speed"]), pwm_min=pwm_min, pwm_max=pwm_max)
    return [
        {
            "op": "MOTOR_DIRECTION",
            "left": direction,
            "right": direction,
            "command_index": index,
        },
        {"op": "LEFT_MOTOR_PWM", "value": pwm_value, "command_index": index},
        {"op": "RIGHT_MOTOR_PWM", "value": pwm_value, "command_index": index},
        {"op": "MOVE_DISTANCE_CM", "distance_cm": distance_cm, "command_index": index},
    ]


def _map_turn(
    command: dict[str, Any], index: int, *, pwm_min: float, pwm_max: float
) -> list[dict[str, Any]]:
    direction = str(command["direction"])
    angle_deg = int(command["angle_deg"])
    pwm_value = _scale_speed(float(command["speed"]), pwm_min=pwm_min, pwm_max=pwm_max)
    if direction == "left":
        left_motor_direction = "backward"
        right_motor_direction = "forward"
    else:
        left_motor_direction = "forward"
        right_motor_direction = "backward"

    return [
        {
            "op": "MOTOR_DIRECTION",
            "left": left_motor_direction,
            "right": right_motor_direction,
            "command_index": index,
        },
        {"op": "LEFT_MOTOR_PWM", "value": pwm_value, "command_index": index},
        {"op": "RIGHT_MOTOR_PWM", "value": pwm_value, "command_index": index},
        {"op": "TURN_ANGLE_DEG", "angle_deg": angle_deg, "command_index": index},
    ]


def _map_stop(index: int) -> list[dict[str, Any]]:
    return [
        {"op": "LEFT_MOTOR_PWM", "value": 0.0, "command_index": index},
        {"op": "RIGHT_MOTOR_PWM", "value": 0.0, "command_index": index},
        {"op": "MOTOR_DIRECTION", "left": "stop", "right": "stop", "command_index": index},
    ]


def _map_wait(command: dict[str, Any], index: int) -> list[dict[str, Any]]:
    return [
        {
            "op": "PAUSE_MS",
            "duration_ms": int(command["duration_ms"]),
            "command_index": index,
        }
    ]


def _map_say(command: dict[str, Any], index: int) -> list[dict[str, Any]]:
    return [
        {"op": "SAY_TEXT", "text": str(command["text"]), "command_index": index},
    ]


def _scale_speed(speed: float, *, pwm_min: float, pwm_max: float) -> float:
    if speed < 0 or speed > 1:
        raise ValueError("speed must be in [0, 1]")
    scaled = pwm_min + (pwm_max - pwm_min) * speed
    return round(scaled, 3)
