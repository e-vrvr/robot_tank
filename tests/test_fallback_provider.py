import pytest

from robot_brain.models import LLMResponse
from robot_brain.providers.fallback import FallbackProviderChain


def test_fallback_provider_uses_secondary_when_primary_fails() -> None:
    chain = FallbackProviderChain(
        providers=[
            ("primary", _FailingProvider("primary down")),
            ("secondary", _SuccessProvider("ok from secondary")),
        ]
    )
    response = chain.complete(
        prompt="PROMPT",
        user_input="hi",
        context=[],
        temperature=0.0,
    )
    assert response.text == "ok from secondary"
    assert chain.last_provider_name == "secondary"
    assert response.raw is not None
    assert response.raw["provider_name"] == "secondary"


def test_fallback_provider_raises_when_all_providers_fail() -> None:
    chain = FallbackProviderChain(
        providers=[
            ("primary", _FailingProvider("primary down")),
            ("secondary", _FailingProvider("secondary down")),
        ]
    )
    with pytest.raises(RuntimeError, match="All providers failed in fallback chain"):
        chain.complete(prompt="PROMPT", user_input="hi", context=[], temperature=0.0)


class _FailingProvider:
    def __init__(self, message: str) -> None:
        self.message = message

    def complete(self, *, prompt: str, user_input: str, context, temperature: float):
        _ = (prompt, user_input, context, temperature)
        raise RuntimeError(self.message)


class _SuccessProvider:
    def __init__(self, text: str) -> None:
        self.text = text

    def complete(self, *, prompt: str, user_input: str, context, temperature: float):
        _ = (prompt, user_input, context, temperature)
        return LLMResponse(text=self.text, model="test-model", raw={})
