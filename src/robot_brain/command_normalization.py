"""Normalize model command payloads into strict schema-compatible forms."""

from __future__ import annotations

import re
from typing import Any


def normalize_generated_payload(
    payload: dict[str, Any], *, user_input: str
) -> dict[str, Any]:
    normalized: dict[str, Any] = dict(payload)
    normalized.setdefault("schema_version", "1.0")
    normalized["type"] = "COMMAND_LIST"

    commands = payload.get("commands")
    if isinstance(commands, dict):
        raw_commands: list[Any] = [commands]
    elif isinstance(commands, list):
        raw_commands = commands
    else:
        raw_commands = _extract_fallback_commands(payload)

    normalized_commands = [
        _normalize_command(command, user_input=user_input)
        for command in raw_commands
    ]
    normalized["commands"] = normalized_commands
    message = normalized.get("assistant_message")
    if not isinstance(message, str) or not message.strip():
        normalized["assistant_message"] = "Executing requested action sequence."
    return normalized


def _extract_fallback_commands(payload: dict[str, Any]) -> list[Any]:
    candidate = payload.get("cmd")
    if isinstance(candidate, str):
        return [{"cmd": candidate}]
    candidate = payload.get("command")
    if isinstance(candidate, str):
        return [{"cmd": candidate}]
    return []


def _normalize_command(command: Any, *, user_input: str) -> dict[str, Any]:
    if isinstance(command, str):
        return _normalize_command({"cmd": command}, user_input=user_input)
    if not isinstance(command, dict):
        return {"cmd": "SAY", "text": "I cannot map this request safely."}

    working = dict(command)
    cmd_token = _normalize_token(
        working.get("cmd") or working.get("type") or working.get("action") or ""
    )
    canonical = _canonical_cmd(cmd_token)

    if canonical == "MOVE":
        direction = _normalize_move_direction(working.get("direction"))
        if direction is None:
            direction = _infer_move_direction(user_input) or "forward"
        return {
            "cmd": "MOVE",
            "direction": direction,
            "distance_cm": _coerce_positive_int(working.get("distance_cm"), default=30),
            "speed": _coerce_speed(working.get("speed"), default=0.4),
        }

    if canonical == "TURN":
        direction = _normalize_turn_direction(working.get("direction"))
        if direction is None:
            direction = _infer_turn_direction(user_input) or "left"
        return {
            "cmd": "TURN",
            "direction": direction,
            "angle_deg": _coerce_positive_int(working.get("angle_deg"), default=45),
            "speed": _coerce_speed(working.get("speed"), default=0.3),
        }

    if canonical == "WAIT":
        return {
            "cmd": "WAIT",
            "duration_ms": _coerce_non_negative_int(working.get("duration_ms"), default=500),
        }

    if canonical == "SAY":
        text = working.get("text")
        if not isinstance(text, str) or not text.strip():
            text = "I cannot map this request safely."
        return {"cmd": "SAY", "text": text.strip()}

    if canonical == "STOP":
        return {"cmd": "STOP"}

    if cmd_token in {"FORWARD", "AHEAD", "GO", "RUN", "MOVE_ON", "MOVEAHEAD"}:
        return {
            "cmd": "MOVE",
            "direction": "forward",
            "distance_cm": _coerce_positive_int(working.get("distance_cm"), default=30),
            "speed": _coerce_speed(working.get("speed"), default=0.4),
        }
    if cmd_token in {"BACK", "BACKWARD", "REVERSE"}:
        return {
            "cmd": "MOVE",
            "direction": "backward",
            "distance_cm": _coerce_positive_int(working.get("distance_cm"), default=30),
            "speed": _coerce_speed(working.get("speed"), default=0.4),
        }
    if cmd_token in {"LEFT", "TURN_LEFT"}:
        return {
            "cmd": "TURN",
            "direction": "left",
            "angle_deg": _coerce_positive_int(working.get("angle_deg"), default=45),
            "speed": _coerce_speed(working.get("speed"), default=0.3),
        }
    if cmd_token in {"RIGHT", "TURN_RIGHT"}:
        return {
            "cmd": "TURN",
            "direction": "right",
            "angle_deg": _coerce_positive_int(working.get("angle_deg"), default=45),
            "speed": _coerce_speed(working.get("speed"), default=0.3),
        }

    return {"cmd": cmd_token or "UNKNOWN"}


def _canonical_cmd(cmd_token: str) -> str:
    aliases = {
        "MOVE": "MOVE",
        "MOVE_FORWARD": "MOVE",
        "MOVE_BACKWARD": "MOVE",
        "TURN": "TURN",
        "TURN_LEFT": "TURN",
        "TURN_RIGHT": "TURN",
        "STOP": "STOP",
        "HALT": "STOP",
        "WAIT": "WAIT",
        "PAUSE": "WAIT",
        "SAY": "SAY",
        "SPEAK": "SAY",
    }
    return aliases.get(cmd_token, "")


def _normalize_token(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    token = value.strip().upper()
    token = re.sub(r"[\s\-]+", "_", token)
    return token


def _normalize_move_direction(value: Any) -> str | None:
    token = _normalize_token(value)
    if token in {"FORWARD", "AHEAD"}:
        return "forward"
    if token in {"BACKWARD", "BACK", "REVERSE"}:
        return "backward"
    return None


def _normalize_turn_direction(value: Any) -> str | None:
    token = _normalize_token(value)
    if token in {"LEFT"}:
        return "left"
    if token in {"RIGHT"}:
        return "right"
    return None


def _infer_move_direction(user_input: str) -> str | None:
    lower = user_input.lower()
    if any(token in lower for token in ("backward", "back", "reverse")):
        return "backward"
    if any(token in lower for token in ("forward", "ahead", "go", "run", "move on")):
        return "forward"
    return None


def _infer_turn_direction(user_input: str) -> str | None:
    lower = user_input.lower()
    if "left" in lower:
        return "left"
    if "right" in lower:
        return "right"
    return None


def _coerce_positive_int(value: Any, *, default: int) -> int:
    if isinstance(value, bool):
        return default
    if isinstance(value, int) and value > 0:
        return value
    if isinstance(value, str):
        digits = re.findall(r"\d+", value)
        if digits:
            parsed = int(digits[0])
            if parsed > 0:
                return parsed
    return default


def _coerce_non_negative_int(value: Any, *, default: int) -> int:
    if isinstance(value, bool):
        return default
    if isinstance(value, int) and value >= 0:
        return value
    if isinstance(value, str):
        digits = re.findall(r"\d+", value)
        if digits:
            parsed = int(digits[0])
            if parsed >= 0:
                return parsed
    return default


def _coerce_speed(value: Any, *, default: float) -> float:
    if isinstance(value, bool):
        return default
    if isinstance(value, (int, float)):
        numeric = float(value)
        if 0 <= numeric <= 1:
            return numeric
    if isinstance(value, str):
        try:
            numeric = float(value)
        except ValueError:
            return default
        if 0 <= numeric <= 1:
            return numeric
    return default
