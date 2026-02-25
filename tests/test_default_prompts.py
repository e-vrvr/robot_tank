from pathlib import Path

from robot_brain.prompt_registry import PromptRegistry


def test_default_prompt_set_contains_required_ids() -> None:
    prompts_dir = Path("prompts")
    registry = PromptRegistry(prompts_dir)
    registry.load()

    required = {
        "system_base",
        "intent_classification",
        "command_generation",
        "fix_invalid_json",
        "smalltalk_response",
    }
    loaded = set(registry.all().keys())
    assert required.issubset(loaded)
