"""Strict V1 robot command schema validation."""

from __future__ import annotations

import json
from typing import Any

from robot_brain.models import ValidationOutcome

_TOP_LEVEL_REQUIRED_KEYS = {"type", "commands", "assistant_message"}
_TOP_LEVEL_OPTIONAL_KEYS = {"schema_version"}
_TOP_LEVEL_KEYS = _TOP_LEVEL_REQUIRED_KEYS | _TOP_LEVEL_OPTIONAL_KEYS
_ALLOWED_CMDS = {"MOVE", "TURN", "STOP", "SAY", "WAIT"}
_SUPPORTED_SCHEMA_VERSIONS = {"1.0"}


def parse_and_validate_command_list(
    raw_json: str,
) -> tuple[dict[str, Any] | None, ValidationOutcome]:
    """Parse JSON text and validate payload against command schema."""
    try:
        payload = json.loads(raw_json)
    except json.JSONDecodeError as exc:
        return None, ValidationOutcome(
            is_valid=False,
            errors=[f"Invalid JSON: {exc.msg} at line {exc.lineno} column {exc.colno}"],
        )

    outcome = validate_command_list_payload(payload)
    if not outcome.is_valid:
        return None, outcome
    if "schema_version" not in payload:
        payload["schema_version"] = "1.0"
    return payload, outcome


def validate_command_list_payload(payload: Any) -> ValidationOutcome:
    errors: list[str] = []
    if not isinstance(payload, dict):
        return ValidationOutcome(
            is_valid=False, errors=["Top-level payload must be an object."]
        )

    extra_top = set(payload) - _TOP_LEVEL_KEYS
    missing_top = _TOP_LEVEL_REQUIRED_KEYS - set(payload)
    if extra_top:
        errors.append(f"Unknown top-level keys: {sorted(extra_top)}")
    if missing_top:
        errors.append(f"Missing top-level keys: {sorted(missing_top)}")

    payload_type = payload.get("type")
    if payload_type != "COMMAND_LIST":
        errors.append("Field 'type' must be exactly 'COMMAND_LIST'.")

    schema_version = payload.get("schema_version", "1.0")
    if not isinstance(schema_version, str):
        errors.append("Field 'schema_version' must be a string when provided.")
    elif schema_version not in _SUPPORTED_SCHEMA_VERSIONS:
        errors.append(
            f"Field 'schema_version' must be one of {sorted(_SUPPORTED_SCHEMA_VERSIONS)}."
        )

    commands = payload.get("commands")
    if not isinstance(commands, list):
        errors.append("Field 'commands' must be a list.")
    else:
        for idx, command in enumerate(commands):
            errors.extend(_validate_single_command(command, idx))

    assistant_message = payload.get("assistant_message")
    if not isinstance(assistant_message, str) or not assistant_message.strip():
        errors.append("Field 'assistant_message' must be a non-empty string.")

    return ValidationOutcome(is_valid=not errors, errors=errors)


def _validate_single_command(command: Any, idx: int) -> list[str]:
    if not isinstance(command, dict):
        return [f"commands[{idx}] must be an object."]

    cmd = command.get("cmd")
    if cmd not in _ALLOWED_CMDS:
        return [f"commands[{idx}].cmd must be one of {sorted(_ALLOWED_CMDS)}."]

    validators = {
        "MOVE": _validate_move,
        "TURN": _validate_turn,
        "STOP": _validate_stop,
        "SAY": _validate_say,
        "WAIT": _validate_wait,
    }
    return validators[cmd](command, idx)


def _validate_move(command: dict[str, Any], idx: int) -> list[str]:
    errors: list[str] = []
    required_keys = {"cmd", "direction", "distance_cm", "speed"}
    errors.extend(_validate_required_and_extra(command, required_keys, idx))

    direction = command.get("direction")
    if direction not in {"forward", "backward"}:
        errors.append(f"commands[{idx}].direction must be 'forward' or 'backward'.")

    distance_cm = command.get("distance_cm")
    if not isinstance(distance_cm, int) or isinstance(distance_cm, bool) or distance_cm <= 0:
        errors.append(f"commands[{idx}].distance_cm must be a positive integer.")

    speed = command.get("speed")
    if not _is_speed_value(speed):
        errors.append(f"commands[{idx}].speed must be a number in range [0, 1].")
    return errors


def _validate_turn(command: dict[str, Any], idx: int) -> list[str]:
    errors: list[str] = []
    required_keys = {"cmd", "direction", "angle_deg", "speed"}
    errors.extend(_validate_required_and_extra(command, required_keys, idx))

    direction = command.get("direction")
    if direction not in {"left", "right"}:
        errors.append(f"commands[{idx}].direction must be 'left' or 'right'.")

    angle_deg = command.get("angle_deg")
    if not isinstance(angle_deg, int) or isinstance(angle_deg, bool) or angle_deg <= 0:
        errors.append(f"commands[{idx}].angle_deg must be a positive integer.")

    speed = command.get("speed")
    if not _is_speed_value(speed):
        errors.append(f"commands[{idx}].speed must be a number in range [0, 1].")
    return errors


def _validate_stop(command: dict[str, Any], idx: int) -> list[str]:
    required_keys = {"cmd"}
    return _validate_required_and_extra(command, required_keys, idx)


def _validate_say(command: dict[str, Any], idx: int) -> list[str]:
    errors: list[str] = []
    required_keys = {"cmd", "text"}
    errors.extend(_validate_required_and_extra(command, required_keys, idx))

    text = command.get("text")
    if not isinstance(text, str) or not text.strip():
        errors.append(f"commands[{idx}].text must be a non-empty string.")
    return errors


def _validate_wait(command: dict[str, Any], idx: int) -> list[str]:
    errors: list[str] = []
    required_keys = {"cmd", "duration_ms"}
    errors.extend(_validate_required_and_extra(command, required_keys, idx))

    duration_ms = command.get("duration_ms")
    if not isinstance(duration_ms, int) or isinstance(duration_ms, bool) or duration_ms < 0:
        errors.append(f"commands[{idx}].duration_ms must be an integer >= 0.")
    return errors


def _validate_required_and_extra(
    command: dict[str, Any], required_keys: set[str], idx: int
) -> list[str]:
    errors: list[str] = []
    extra = set(command) - required_keys
    missing = required_keys - set(command)
    if extra:
        errors.append(f"commands[{idx}] has unknown fields: {sorted(extra)}")
    if missing:
        errors.append(f"commands[{idx}] missing required fields: {sorted(missing)}")
    return errors


def _is_speed_value(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    if not isinstance(value, (int, float)):
        return False
    return 0 <= float(value) <= 1
