"""Reloadable prompt registry."""

from __future__ import annotations

from pathlib import Path

from robot_brain.models import PromptRef
from robot_brain.prompt_loader import PromptFormatError
from robot_brain.prompt_loader import PromptTemplate
from robot_brain.prompt_loader import load_prompt_file


class PromptRegistry:
    def __init__(self, prompts_dir: str | Path) -> None:
        self._prompts_dir = Path(prompts_dir)
        self._prompts: dict[str, PromptTemplate] = {}

    def load(self) -> None:
        if not self._prompts_dir.exists():
            raise FileNotFoundError(f"Prompts directory not found: {self._prompts_dir}")

        loaded: dict[str, PromptTemplate] = {}
        for file_path in sorted(self._prompts_dir.glob("*.md")):
            prompt = load_prompt_file(file_path)
            if prompt.prompt_id in loaded:
                raise PromptFormatError(
                    f"Duplicate prompt id '{prompt.prompt_id}' in {file_path}"
                )
            loaded[prompt.prompt_id] = prompt
        self._prompts = loaded

    def reload(self) -> None:
        self.load()

    def get(self, prompt_id: str) -> PromptTemplate:
        try:
            return self._prompts[prompt_id]
        except KeyError as exc:
            raise KeyError(f"Prompt '{prompt_id}' not loaded.") from exc

    def refs(self, prompt_ids: list[str]) -> list[PromptRef]:
        refs: list[PromptRef] = []
        for prompt_id in prompt_ids:
            prompt = self.get(prompt_id)
            refs.append(
                PromptRef(
                    prompt_id=prompt.prompt_id,
                    version=prompt.version,
                    sha256=prompt.sha256,
                )
            )
        return refs

    def all(self) -> dict[str, PromptTemplate]:
        return dict(self._prompts)
