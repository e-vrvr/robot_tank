"""Conversation memory implementations."""

from __future__ import annotations

from collections import deque

from robot_brain.interfaces import MemoryStore


class RollingMemoryStore(MemoryStore):
    def __init__(self, max_messages: int = 12) -> None:
        if max_messages <= 0:
            raise ValueError("max_messages must be > 0")
        self._messages: deque[dict[str, str]] = deque(maxlen=max_messages)

    def add_user_message(self, content: str) -> None:
        self._messages.append({"role": "user", "content": content})

    def add_assistant_message(self, content: str) -> None:
        self._messages.append({"role": "assistant", "content": content})

    def get_context_window(self) -> list[dict[str, str]]:
        return list(self._messages)
