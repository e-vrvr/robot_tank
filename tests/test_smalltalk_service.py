from pathlib import Path

from robot_brain.prompt_registry import PromptRegistry
from robot_brain.providers.local_rule_based import LocalRuleBasedProvider
from robot_brain.services.smalltalk import SmalltalkService


def test_smalltalk_service_returns_text(tmp_path: Path) -> None:
    (tmp_path / "smalltalk_response.md").write_text(
        "---\nid: smalltalk_response\nversion: v1\n---\nSMALLTALK\n",
        encoding="utf-8",
    )
    registry = PromptRegistry(tmp_path)
    registry.load()
    service = SmalltalkService(provider=LocalRuleBasedProvider(), prompt_registry=registry)
    result = service.respond("tell me a joke", [])
    assert "robot" in result.message.lower() or "joke" in result.message.lower()
