"""Offline local provider used as MVP default."""

from __future__ import annotations

import json
import re

from robot_brain.models import LLMResponse
from robot_brain.models import LLMUsage


class LocalRuleBasedProvider:
    model_name = "local-rule-v1"

    def healthcheck(self) -> tuple[bool, str]:
        return True, "Local rule-based provider ready."

    def complete(
        self,
        *,
        prompt: str,
        user_input: str,
        context: list[dict[str, str]],
        temperature: float,
    ) -> LLMResponse:
        _ = (context, temperature)
        mode = _detect_prompt_mode(prompt)
        if mode == "INTENT_CLASSIFICATION":
            text = json.dumps(_classify_intent(user_input))
        elif mode in {"COMMAND_GENERATION", "FIX_INVALID_JSON"}:
            text = json.dumps(_generate_command_list(user_input))
        else:
            text = _smalltalk_reply(user_input)
        return LLMResponse(
            text=text,
            model=self.model_name,
            usage=LLMUsage(prompt_tokens=None, completion_tokens=None, total_tokens=None),
        )


def _detect_prompt_mode(prompt: str) -> str:
    upper = prompt.upper()
    if "INTENT_CLASSIFICATION" in upper:
        return "INTENT_CLASSIFICATION"
    if "FIX_INVALID_JSON" in upper:
        return "FIX_INVALID_JSON"
    if "COMMAND_GENERATION" in upper:
        return "COMMAND_GENERATION"
    return "SMALLTALK"


def _classify_intent(user_input: str) -> dict[str, object]:
    text = user_input.lower()
    action_patterns = (
        r"\bmove\b",
        r"\bturn\b",
        r"\bstop\b",
        r"\bscan\b",
        r"\bwait\b",
        r"\bforward\b",
        r"\bbackward\b",
        r"\bback\b",
        r"\bleft\b",
        r"\bright\b",
        r"\bahead\b",
        r"\breverse\b",
        r"\brun\b",
    )
    has_action = any(re.search(pattern, text) for pattern in action_patterns)
    if has_action and any(
        word in text for word in ("joke", "how are you", "hello", "hi")
    ):
        intent = "MIXED"
        reason = "Input includes both social and robot action language."
        confidence = 0.7
    elif has_action:
        intent = "ROBOT_ACTION"
        reason = "Input primarily requests robot movement or action."
        confidence = 0.9
    else:
        intent = "SMALLTALK"
        reason = "Input is conversational and does not request robot movement."
        confidence = 0.9
    return {"intent": intent, "reasoning_summary": reason, "confidence": confidence}


def _generate_command_list(user_input: str) -> dict[str, object]:
    text = user_input.lower()
    commands: list[dict[str, object]] = []

    move_command = _extract_move_command(text)
    if move_command is not None:
        commands.append(move_command)

    turn_match = re.search(r"turn\s+(left|right)\s+(\d+)", text)
    if turn_match:
        commands.append(
            {
                "cmd": "TURN",
                "direction": turn_match.group(1),
                "angle_deg": int(turn_match.group(2)),
                "speed": 0.3,
            }
        )

    wait_match = re.search(r"wait\s+(\d+)\s*(ms|milliseconds)?", text)
    if wait_match:
        commands.append({"cmd": "WAIT", "duration_ms": int(wait_match.group(1))})

    if "scan" in text:
        commands.extend(
            [
                {"cmd": "TURN", "direction": "left", "angle_deg": 90, "speed": 0.25},
                {"cmd": "TURN", "direction": "right", "angle_deg": 180, "speed": 0.25},
                {"cmd": "TURN", "direction": "left", "angle_deg": 90, "speed": 0.25},
            ]
        )

    if "stop" in text:
        commands.append({"cmd": "STOP"})

    if not commands:
        commands.append({"cmd": "SAY", "text": "I cannot map this to a safe action."})
        assistant_message = (
            "I could not infer a safe robot action from your request, so I will not move."
        )
    else:
        assistant_message = "Executing requested action sequence."

    return {
        "schema_version": "1.0",
        "type": "COMMAND_LIST",
        "commands": commands,
        "assistant_message": assistant_message,
    }


def _extract_move_command(text: str) -> dict[str, object] | None:
    direction = _infer_move_direction(text)
    if direction is None:
        return None

    explicit_distance = re.search(r"(move|go|run)\s+[a-z\s]*?(\d+)\s*cm", text)
    if explicit_distance:
        distance_cm = int(explicit_distance.group(2))
    else:
        distance_cm = 30

    return {
        "cmd": "MOVE",
        "direction": direction,
        "distance_cm": distance_cm,
        "speed": 0.4,
    }


def _infer_move_direction(text: str) -> str | None:
    backward_patterns = (
        r"\bmove\s+backward\b",
        r"\bmove\s+back\b",
        r"\bgo\s+backward\b",
        r"\bgo\s+back\b",
        r"\breverse\b",
        r"\bbackward\b",
    )
    if any(re.search(pattern, text) for pattern in backward_patterns):
        return "backward"

    forward_patterns = (
        r"\bmove\s+forward\b",
        r"\bmove\s+ahead\b",
        r"\bmove\s+on\b",
        r"\bgo\s+forward\b",
        r"\bgo\s+ahead\b",
        r"\bforward\b",
        r"\bahead\b",
        r"\brun\b",
    )
    if any(re.search(pattern, text) for pattern in forward_patterns):
        return "forward"
    return None


def _smalltalk_reply(user_input: str) -> str:
    if "joke" in user_input.lower():
        return "Why did the robot bring a ladder? To reach the next level."
    return "I am ready to chat or control the robot with safe commands."
