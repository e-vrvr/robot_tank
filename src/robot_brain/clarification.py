"""Ambiguity detection helpers for clarification-first behavior."""

from __future__ import annotations

from robot_brain.models import IntentType

_AMBIGUITY_MARKERS = (
    " maybe ",
    " or ",
    " not sure ",
    " if possible ",
)


def should_request_clarification(intent: IntentType, user_input: str) -> bool:
    text = f" {user_input.strip().lower()} "
    if intent == IntentType.MIXED and any(marker in text for marker in _AMBIGUITY_MARKERS):
        return True
    if "?" in user_input and any(marker in text for marker in (" maybe ", " or ")):
        return True
    return False
