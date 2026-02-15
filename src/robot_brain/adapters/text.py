"""Terminal text adapters."""

from __future__ import annotations

from robot_brain.interfaces import InputAdapter
from robot_brain.interfaces import OutputAdapter


class TextInputAdapter(InputAdapter):
    def __init__(self, prompt: str = "> ") -> None:
        self._prompt = prompt

    def read(self) -> str:
        return input(self._prompt).strip()


class TextOutputAdapter(OutputAdapter):
    def write(self, message: str) -> None:
        print(message)
