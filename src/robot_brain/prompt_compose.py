"""Utilities for composing layered system prompts."""

from __future__ import annotations

from robot_brain.prompt_loader import PromptTemplate


def compose_system_prompt(
    *,
    task_prompt: PromptTemplate,
    base_prompt: PromptTemplate | None,
) -> str:
    if base_prompt is None:
        return task_prompt.body
    return (
        f"{base_prompt.body}\n\n"
        f"---\n"
        f"TASK_PROMPT[{task_prompt.prompt_id}@{task_prompt.version}]\n"
        f"---\n"
        f"{task_prompt.body}"
    )
