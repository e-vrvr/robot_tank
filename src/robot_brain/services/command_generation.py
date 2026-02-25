"""Robot command generation service."""

from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any

from robot_brain.capability_registry import CapabilityRegistry
from robot_brain.command_normalization import normalize_generated_payload
from robot_brain.interfaces import LLMProvider
from robot_brain.models import LLMResponse
from robot_brain.models import ValidationOutcome
from robot_brain.prompt_compose import compose_system_prompt
from robot_brain.prompt_loader import PromptTemplate
from robot_brain.prompt_registry import PromptRegistry


@dataclass(slots=True)
class CommandGenerationResult:
    payload: dict[str, Any] | None
    validation: ValidationOutcome
    response: LLMResponse
    prompt: PromptTemplate
    base_prompt: PromptTemplate | None
    retries_used: int
    attempts: list[dict[str, Any]]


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
        base_prompt_id: str = "system_base",
        temperature: float = 0.0,
        max_retries: int = 1,
    ) -> None:
        self.provider = provider
        self.prompt_registry = prompt_registry
        self.capability_registry = capability_registry or CapabilityRegistry.with_defaults()
        self.capability_id = capability_id
        self.generation_prompt_id = generation_prompt_id
        self.fix_prompt_id = fix_prompt_id
        self.base_prompt_id = base_prompt_id
        self.temperature = temperature
        self.max_retries = max_retries

    def generate(
        self, user_input: str, context: list[dict[str, str]]
    ) -> CommandGenerationResult:
        attempts: list[dict[str, Any]] = []
        prompt = self.prompt_registry.get(self.generation_prompt_id)
        base_prompt = _get_optional_prompt(self.prompt_registry, self.base_prompt_id)
        response = self.provider.complete(
            prompt=compose_system_prompt(task_prompt=prompt, base_prompt=base_prompt),
            user_input=user_input,
            context=context,
            temperature=self.temperature,
        )
        payload, validation, normalized_candidate = _normalize_and_validate(
            raw_text=response.text,
            user_input=user_input,
            capability_registry=self.capability_registry,
            capability_id=self.capability_id,
        )
        attempts.append(
            _build_attempt_record(
                phase="initial",
                raw_response_text=response.text,
                normalized_candidate=normalized_candidate,
                validation=validation,
            )
        )
        retries_used = 0
        if validation.is_valid:
            return CommandGenerationResult(
                payload=payload,
                validation=validation,
                response=response,
                prompt=prompt,
                base_prompt=base_prompt,
                retries_used=retries_used,
                attempts=attempts,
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
                prompt=compose_system_prompt(task_prompt=fix_prompt, base_prompt=base_prompt),
                user_input=fix_user_input,
                context=context,
                temperature=self.temperature,
            )
            payload, validation, normalized_candidate = _normalize_and_validate(
                raw_text=current_response.text,
                user_input=user_input,
                capability_registry=self.capability_registry,
                capability_id=self.capability_id,
            )
            attempts.append(
                _build_attempt_record(
                    phase=f"retry_{retries_used}",
                    raw_response_text=current_response.text,
                    normalized_candidate=normalized_candidate,
                    validation=validation,
                )
            )
            current_prompt = fix_prompt

        return CommandGenerationResult(
            payload=payload,
            validation=validation,
            response=current_response,
            prompt=current_prompt,
            base_prompt=base_prompt,
            retries_used=retries_used,
            attempts=attempts,
        )


def _get_optional_prompt(
    prompt_registry: PromptRegistry, prompt_id: str
) -> PromptTemplate | None:
    try:
        return prompt_registry.get(prompt_id)
    except KeyError:
        return None


def _normalize_and_validate(
    *,
    raw_text: str,
    user_input: str,
    capability_registry: CapabilityRegistry,
    capability_id: str,
) -> tuple[dict[str, Any] | None, ValidationOutcome, dict[str, Any] | None]:
    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError:
        payload, validation = capability_registry.parse_and_validate(capability_id, raw_text)
        return payload, validation, None

    if isinstance(parsed, dict):
        normalized = normalize_generated_payload(parsed, user_input=user_input)
        payload, validation = capability_registry.parse_and_validate(
            capability_id, json.dumps(normalized)
        )
        return payload, validation, normalized
    payload, validation = capability_registry.parse_and_validate(capability_id, raw_text)
    return payload, validation, None


def _build_attempt_record(
    *,
    phase: str,
    raw_response_text: str,
    normalized_candidate: dict[str, Any] | None,
    validation: ValidationOutcome,
) -> dict[str, Any]:
    record: dict[str, Any] = {
        "phase": phase,
        "raw_response_text": raw_response_text,
        "is_valid": validation.is_valid,
        "validation_errors": validation.errors,
    }
    if normalized_candidate is not None:
        record["normalized_candidate"] = normalized_candidate
    return record
