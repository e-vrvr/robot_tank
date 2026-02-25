from pathlib import Path

from robot_brain.models import LLMResponse
from robot_brain.prompt_registry import PromptRegistry
from robot_brain.providers.local_rule_based import LocalRuleBasedProvider
from robot_brain.services.command_generation import CommandGenerationService
import pytest


def test_command_generation_service_valid_from_local_provider(tmp_path: Path) -> None:
    _write_prompts(tmp_path)
    registry = PromptRegistry(tmp_path)
    registry.load()
    service = CommandGenerationService(
        provider=LocalRuleBasedProvider(),
        prompt_registry=registry,
        max_retries=1,
    )
    result = service.generate("move forward 30cm", [])
    assert result.validation.is_valid is True
    assert result.payload is not None
    assert result.payload["commands"][0]["cmd"] == "MOVE"
    assert result.retries_used == 0
    assert len(result.attempts) == 1
    assert result.attempts[0]["phase"] == "initial"
    assert result.attempts[0]["is_valid"] is True


def test_command_generation_retries_on_invalid_json(tmp_path: Path) -> None:
    _write_prompts(tmp_path)
    registry = PromptRegistry(tmp_path)
    registry.load()

    provider = _SequenceProvider(
        responses=[
            "not-json",
            '{"type":"COMMAND_LIST","commands":[{"cmd":"STOP"}],"assistant_message":"ok"}',
        ]
    )
    service = CommandGenerationService(
        provider=provider,
        prompt_registry=registry,
        max_retries=1,
    )
    result = service.generate("stop", [])
    assert result.validation.is_valid is True
    assert result.retries_used == 1
    assert result.payload is not None
    assert result.payload["commands"][0]["cmd"] == "STOP"
    assert len(result.attempts) == 2
    assert result.attempts[0]["raw_response_text"] == "not-json"
    assert result.attempts[0]["is_valid"] is False
    assert result.attempts[1]["phase"] == "retry_1"
    assert result.attempts[1]["is_valid"] is True


def test_command_generation_raises_for_unknown_capability_id(tmp_path: Path) -> None:
    _write_prompts(tmp_path)
    registry = PromptRegistry(tmp_path)
    registry.load()
    service = CommandGenerationService(
        provider=LocalRuleBasedProvider(),
        prompt_registry=registry,
        capability_id="UNKNOWN_CAPABILITY",
        max_retries=1,
    )
    with pytest.raises(KeyError, match="UNKNOWN_CAPABILITY"):
        service.generate("move forward 30cm", [])


def test_command_generation_composes_system_base_prompt_when_available(tmp_path: Path) -> None:
    (tmp_path / "system_base.md").write_text(
        "---\nid: system_base\nversion: v1\n---\nROBOT BRAIN\nBASE_RULES\n",
        encoding="utf-8",
    )
    _write_prompts(tmp_path)
    registry = PromptRegistry(tmp_path)
    registry.load()
    provider = _CaptureGenerationPromptProvider()
    service = CommandGenerationService(
        provider=provider,
        prompt_registry=registry,
        max_retries=1,
    )
    result = service.generate("stop", [])
    assert result.validation.is_valid is True
    assert provider.last_prompt is not None
    assert "BASE_RULES" in provider.last_prompt
    assert "TASK_PROMPT[command_generation@v1]" in provider.last_prompt


def test_command_generation_normalizes_forward_alias_into_valid_move(tmp_path: Path) -> None:
    _write_prompts(tmp_path)
    registry = PromptRegistry(tmp_path)
    registry.load()
    provider = _SequenceProvider(
        responses=[
            '{"type":"COMMAND_LIST","commands":[{"cmd":"FORWARD"}],"assistant_message":"ok"}'
        ]
    )
    service = CommandGenerationService(
        provider=provider,
        prompt_registry=registry,
        max_retries=1,
    )
    result = service.generate("move forward", [])
    assert result.validation.is_valid is True
    assert result.payload is not None
    command = result.payload["commands"][0]
    assert command["cmd"] == "MOVE"
    assert command["direction"] == "forward"


def test_command_generation_normalizes_type_key_commands_into_schema(tmp_path: Path) -> None:
    _write_prompts(tmp_path)
    registry = PromptRegistry(tmp_path)
    registry.load()
    provider = _SequenceProvider(
        responses=[
            (
                '{"type":"COMMAND_LIST","commands":['
                '{"type":"MOVE","direction":"forward","distance_cm":30,"speed":0.4},'
                '{"type":"TURN","direction":"left","angle_deg":90,"speed":0.3}'
                '],"assistant_message":"Moving forward then turning left."}'
            )
        ]
    )
    service = CommandGenerationService(
        provider=provider,
        prompt_registry=registry,
        max_retries=1,
    )
    result = service.generate("move forward then turn left", [])
    assert result.validation.is_valid is True
    assert result.payload is not None
    assert result.payload["commands"][0]["cmd"] == "MOVE"
    assert result.payload["commands"][1]["cmd"] == "TURN"


class _SequenceProvider:
    def __init__(self, responses: list[str]) -> None:
        self._responses = responses
        self._idx = 0

    def complete(self, *, prompt: str, user_input: str, context, temperature: float):
        _ = (prompt, user_input, context, temperature)
        text = self._responses[self._idx]
        self._idx = min(self._idx + 1, len(self._responses) - 1)
        return LLMResponse(text=text, model="sequence-test")


class _CaptureGenerationPromptProvider:
    def __init__(self) -> None:
        self.last_prompt: str | None = None

    def complete(self, *, prompt: str, user_input: str, context, temperature: float):
        _ = (user_input, context, temperature)
        self.last_prompt = prompt
        return LLMResponse(
            text='{"schema_version":"1.0","type":"COMMAND_LIST","commands":[{"cmd":"STOP"}],"assistant_message":"ok"}',
            model="capture-generation-provider",
        )


def _write_prompts(tmp_path: Path) -> None:
    (tmp_path / "command_generation.md").write_text(
        "---\nid: command_generation\nversion: v1\n---\nCOMMAND_GENERATION\n",
        encoding="utf-8",
    )
    (tmp_path / "fix_invalid_json.md").write_text(
        "---\nid: fix_invalid_json\nversion: v1\n---\nFIX_INVALID_JSON\n",
        encoding="utf-8",
    )
