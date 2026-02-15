"""Wake phrase parsing utilities."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(slots=True)
class WakePhraseParseResult:
    addressed: bool
    robot_name: str
    original_text: str
    normalized_text: str


def parse_wake_phrase(text: str, robot_name: str) -> WakePhraseParseResult:
    pattern = rf"^\s*hey\s+{re.escape(robot_name)}\s*[,!:.-]?\s*(.*)$"
    match = re.match(pattern, text, flags=re.IGNORECASE)
    if not match:
        return WakePhraseParseResult(
            addressed=False,
            robot_name=robot_name,
            original_text=text,
            normalized_text=text.strip(),
        )
    normalized = match.group(1).strip()
    return WakePhraseParseResult(
        addressed=True,
        robot_name=robot_name,
        original_text=text,
        normalized_text=normalized,
    )
