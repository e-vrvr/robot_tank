"""Smalltalk response service."""

from __future__ import annotations

from dataclasses import dataclass

from robot_brain.interfaces import LLMProvider
from robot_brain.models import LLMResponse
from robot_brain.prompt_compose import compose_system_prompt
from robot_brain.prompt_loader import PromptTemplate
from robot_brain.prompt_registry import PromptRegistry


@dataclass(slots=True)
class SmalltalkResult:
    message: str
    response: LLMResponse
    prompt: PromptTemplate
    base_prompt: PromptTemplate | None


class SmalltalkService:
    def __init__(
        self,
        *,
        provider: LLMProvider,
        prompt_registry: PromptRegistry,
        prompt_id: str = "smalltalk_response",
        base_prompt_id: str = "system_base",
        temperature: float = 0.2,
    ) -> None:
        self.provider = provider
        self.prompt_registry = prompt_registry
        self.prompt_id = prompt_id
        self.base_prompt_id = base_prompt_id
        self.temperature = temperature

    def respond(self, user_input: str, context: list[dict[str, str]]) -> SmalltalkResult:
        prompt = self.prompt_registry.get(self.prompt_id)
        base_prompt = _get_optional_prompt(self.prompt_registry, self.base_prompt_id)
        response = self.provider.complete(
            prompt=compose_system_prompt(task_prompt=prompt, base_prompt=base_prompt),
            user_input=user_input,
            context=context,
            temperature=self.temperature,
        )
        return SmalltalkResult(
            message=response.text.strip(),
            response=response,
            prompt=prompt,
            base_prompt=base_prompt,
        )


def _get_optional_prompt(
    prompt_registry: PromptRegistry, prompt_id: str
) -> PromptTemplate | None:
    try:
        return prompt_registry.get(prompt_id)
    except KeyError:
        return None
