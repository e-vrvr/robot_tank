"""Robot command generation service."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from robot_brain.capability_registry import CapabilityRegistry
from robot_brain.interfaces import LLMProvider
from robot_brain.models import LLMResponse
from robot_brain.models import ValidationOutcome
from robot_brain.prompt_loader import PromptTemplate
from robot_brain.prompt_registry import PromptRegistry


@dataclass(slots=True)
class CommandGenerationResult:
    payload: dict[str, Any] | None
    validation: ValidationOutcome
    response: LLMResponse
    prompt: PromptTemplate
    retries_used: int


class CommandGenerationService:
    def __init__(
        self,
        *,
        provider: LLMProvider,
        prompt_registry: PromptRegistry,
        capability_registry: CapabilityRegistry | None = None,
        capability_id: str = "COMMAND_LIST",
        generation_prompt_id: str = "command_generation",
        fix_prompt_id: str = "fix_invalid_json",
        temperature: float = 0.0,
        max_retries: int = 1,
    ) -> None:
        self.provider = provider
        self.prompt_registry = prompt_registry
        self.capability_registry = capability_registry or CapabilityRegistry.with_defaults()
        self.capability_id = capability_id
        self.generation_prompt_id = generation_prompt_id
        self.fix_prompt_id = fix_prompt_id
        self.temperature = temperature
        self.max_retries = max_retries

    def generate(
        self, user_input: str, context: list[dict[str, str]]
    ) -> CommandGenerationResult:
        prompt = self.prompt_registry.get(self.generation_prompt_id)
        response = self.provider.complete(
            prompt=prompt.body,
            user_input=user_input,
            context=context,
            temperature=self.temperature,
        )
        payload, validation = self.capability_registry.parse_and_validate(
            self.capability_id, response.text
        )
        retries_used = 0
        if validation.is_valid:
            return CommandGenerationResult(
                payload=payload,
                validation=validation,
                response=response,
                prompt=prompt,
                retries_used=retries_used,
            )

        current_response = response
        current_prompt = prompt
        while retries_used < self.max_retries and not validation.is_valid:
            retries_used += 1
            fix_prompt = self.prompt_registry.get(self.fix_prompt_id)
            fix_user_input = (
                "Original user input:\n"
                f"{user_input}\n\n"
                "Your previous output was invalid. Fix it to strict schema JSON only.\n"
                f"Invalid output:\n{current_response.text}\n\n"
                f"Validation errors:\n{validation.errors}"
            )
            current_response = self.provider.complete(
                prompt=fix_prompt.body,
                user_input=fix_user_input,
                context=context,
                temperature=self.temperature,
            )
            payload, validation = self.capability_registry.parse_and_validate(
                self.capability_id, current_response.text
            )
            current_prompt = fix_prompt

        return CommandGenerationResult(
            payload=payload,
            validation=validation,
            response=current_response,
            prompt=current_prompt,
            retries_used=retries_used,
        )
