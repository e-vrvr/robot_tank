from pathlib import Path

from robot_brain.models import IntentType
from robot_brain.prompt_registry import PromptRegistry
from robot_brain.providers.local_rule_based import LocalRuleBasedProvider
from robot_brain.services.classifier import IntentClassifierService


def test_classifier_service_uses_provider_and_prompt(tmp_path: Path) -> None:
    (tmp_path / "intent.md").write_text(
        "---\n"
        "id: intent_classification\n"
        "version: v1\n"
        "---\n"
        "INTENT_CLASSIFICATION\n"
        "Return JSON.\n",
        encoding="utf-8",
    )
    registry = PromptRegistry(tmp_path)
    registry.load()
    service = IntentClassifierService(
        provider=LocalRuleBasedProvider(),
        prompt_registry=registry,
    )
    result, response, prompt = service.classify("move forward 30cm", [])
    assert result.intent == IntentType.ROBOT_ACTION
    assert result.confidence >= 0.0
    assert response.model == "local-rule-v1"
    assert prompt.prompt_id == "intent_classification"


def test_classifier_service_clamps_confidence_range(tmp_path: Path) -> None:
    (tmp_path / "intent.md").write_text(
        "---\n"
        "id: intent_classification\n"
        "version: v1\n"
        "---\n"
        "INTENT_CLASSIFICATION\n",
        encoding="utf-8",
    )
    registry = PromptRegistry(tmp_path)
    registry.load()
    service = IntentClassifierService(
        provider=_ConfidenceProvider(),
        prompt_registry=registry,
    )

    low, _, _ = service.classify("a", [])
    high, _, _ = service.classify("b", [])
    bad, _, _ = service.classify("c", [])
    assert low.confidence == 0.0
    assert high.confidence == 1.0
    assert bad.confidence == 0.5


class _ConfidenceProvider:
    def __init__(self) -> None:
        self._calls = 0

    def complete(self, *, prompt: str, user_input: str, context, temperature: float):
        _ = (prompt, user_input, context, temperature)
        self._calls += 1
        if self._calls == 1:
            text = '{"intent":"SMALLTALK","reasoning_summary":"x","confidence":-1}'
        elif self._calls == 2:
            text = '{"intent":"SMALLTALK","reasoning_summary":"x","confidence":5}'
        else:
            text = '{"intent":"SMALLTALK","reasoning_summary":"x","confidence":"bad"}'
        from robot_brain.models import LLMResponse

        return LLMResponse(text=text, model="confidence-provider")
