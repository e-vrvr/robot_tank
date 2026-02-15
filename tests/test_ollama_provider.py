import json
from urllib import error

import pytest

from robot_brain.providers.ollama import OllamaProvider
from robot_brain.providers.ollama import _build_payload


def test_build_payload_forces_json_for_structured_prompt() -> None:
    payload = _build_payload(
        model="qwen2.5:7b",
        prompt="COMMAND_GENERATION",
        user_input="move forward 30cm",
        context=[],
        temperature=0.0,
    )
    assert payload["format"] == "json"
    assert payload["messages"][0]["role"] == "system"
    assert payload["messages"][-1]["role"] == "user"


def test_build_payload_does_not_force_json_for_smalltalk_prompt() -> None:
    payload = _build_payload(
        model="qwen2.5:7b",
        prompt="SMALLTALK",
        user_input="tell me a joke",
        context=[],
        temperature=0.2,
    )
    assert "format" not in payload


def test_complete_parses_ollama_response(monkeypatch) -> None:
    provider = OllamaProvider(base_url="http://localhost:11434", model="qwen2.5:7b")
    response_payload = {
        "model": "qwen2.5:7b",
        "message": {"content": '{"intent":"ROBOT_ACTION"}'},
        "prompt_eval_count": 11,
        "eval_count": 7,
    }

    class _FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return json.dumps(response_payload).encode("utf-8")

    monkeypatch.setattr(
        "robot_brain.providers.ollama.request.urlopen",
        lambda req, timeout: _FakeResponse(),
    )
    result = provider.complete(
        prompt="INTENT_CLASSIFICATION",
        user_input="move forward 30cm",
        context=[],
        temperature=0.0,
    )
    assert result.text == '{"intent":"ROBOT_ACTION"}'
    assert result.usage.prompt_tokens == 11
    assert result.usage.completion_tokens == 7
    assert result.usage.total_tokens == 18


def test_complete_raises_helpful_error_when_ollama_unreachable(monkeypatch) -> None:
    provider = OllamaProvider(base_url="http://localhost:11434")

    def _raise_url_error(req, timeout):
        _ = (req, timeout)
        raise error.URLError("connection refused")

    monkeypatch.setattr("robot_brain.providers.ollama.request.urlopen", _raise_url_error)
    with pytest.raises(RuntimeError, match="Is Ollama running"):
        provider.complete(
            prompt="SMALLTALK",
            user_input="hello",
            context=[],
            temperature=0.0,
        )


def test_complete_raises_when_content_missing(monkeypatch) -> None:
    provider = OllamaProvider(base_url="http://localhost:11434")
    response_payload = {"model": "qwen2.5:7b", "message": {"content": None}}

    class _FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return json.dumps(response_payload).encode("utf-8")

    monkeypatch.setattr(
        "robot_brain.providers.ollama.request.urlopen",
        lambda req, timeout: _FakeResponse(),
    )
    with pytest.raises(RuntimeError, match="missing message content"):
        provider.complete(
            prompt="SMALLTALK",
            user_input="hello",
            context=[],
            temperature=0.0,
        )
