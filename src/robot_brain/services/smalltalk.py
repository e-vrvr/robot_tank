"""Smalltalk response service."""

from __future__ import annotations

from dataclasses import dataclass

from robot_brain.interfaces import LLMProvider
from robot_brain.models import LLMResponse
from robot_brain.prompt_loader import PromptTemplate
from robot_brain.prompt_registry import PromptRegistry


@dataclass(slots=True)
class SmalltalkResult:
    message: str
    response: LLMResponse
    prompt: PromptTemplate


class SmalltalkService:
    def __init__(
        self,
        *,
        provider: LLMProvider,
        prompt_registry: PromptRegistry,
        prompt_id: str = "smalltalk_response",
        temperature: float = 0.2,
    ) -> None:
        self.provider = provider
        self.prompt_registry = prompt_registry
        self.prompt_id = prompt_id
        self.temperature = temperature

    def respond(self, user_input: str, context: list[dict[str, str]]) -> SmalltalkResult:
        prompt = self.prompt_registry.get(self.prompt_id)
        response = self.provider.complete(
            prompt=prompt.body,
            user_input=user_input,
            context=context,
            temperature=self.temperature,
        )
        return SmalltalkResult(message=response.text.strip(), response=response, prompt=prompt)
