"""Intent classification service."""

from __future__ import annotations

import json

from robot_brain.interfaces import LLMProvider
from robot_brain.models import ClassificationResult
from robot_brain.models import IntentType
from robot_brain.models import LLMResponse
from robot_brain.prompt_loader import PromptTemplate
from robot_brain.prompt_registry import PromptRegistry


class IntentClassifierService:
    def __init__(
        self,
        *,
        provider: LLMProvider,
        prompt_registry: PromptRegistry,
        prompt_id: str = "intent_classification",
        temperature: float = 0.0,
    ) -> None:
        self.provider = provider
        self.prompt_registry = prompt_registry
        self.prompt_id = prompt_id
        self.temperature = temperature

    def classify(
        self, user_input: str, context: list[dict[str, str]]
    ) -> tuple[ClassificationResult, LLMResponse, PromptTemplate]:
        prompt = self.prompt_registry.get(self.prompt_id)
        response = self.provider.complete(
            prompt=prompt.body,
            user_input=user_input,
            context=context,
            temperature=self.temperature,
        )
        result = _parse_classification(response.text)
        return result, response, prompt


def _parse_classification(raw_text: str) -> ClassificationResult:
    try:
        payload = json.loads(raw_text)
    except json.JSONDecodeError:
        return ClassificationResult(
            intent=IntentType.UNSUPPORTED,
            reasoning_summary="Classifier output was not valid JSON.",
            confidence=0.0,
        )

    intent_raw = str(payload.get("intent", "UNSUPPORTED")).upper()
    reasoning = str(payload.get("reasoning_summary", "")).strip()
    confidence = _parse_confidence(payload.get("confidence", 1.0))
    intent = IntentType.UNSUPPORTED
    for item in IntentType:
        if item.value == intent_raw:
            intent = item
            break

    if not reasoning:
        reasoning = "No reasoning summary provided by classifier."
    return ClassificationResult(
        intent=intent,
        reasoning_summary=reasoning,
        confidence=confidence,
    )


def _parse_confidence(value: object) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return 0.5
    if parsed < 0:
        return 0.0
    if parsed > 1:
        return 1.0
    return parsed
