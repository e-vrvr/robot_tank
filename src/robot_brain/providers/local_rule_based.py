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
    action_words = (
        "move",
        "turn",
        "stop",
        "scan",
        "wait",
        "forward",
        "backward",
        "left",
        "right",
    )
    if any(word in text for word in action_words) and any(
        word in text for word in ("joke", "how are you", "hello", "hi")
    ):
        intent = "MIXED"
        reason = "Input includes both social and robot action language."
        confidence = 0.7
    elif any(word in text for word in action_words):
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

    move_match = re.search(r"move\s+(forward|backward)\s+(\d+)\s*cm", text)
    if move_match:
        commands.append(
            {
                "cmd": "MOVE",
                "direction": move_match.group(1),
                "distance_cm": int(move_match.group(2)),
                "speed": 0.4,
            }
        )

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


def _smalltalk_reply(user_input: str) -> str:
    if "joke" in user_input.lower():
        return "Why did the robot bring a ladder? To reach the next level."
    return "I am ready to chat or control the robot with safe commands."
