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
    assert response.model == "local-rule-v1"
    assert prompt.prompt_id == "intent_classification"
