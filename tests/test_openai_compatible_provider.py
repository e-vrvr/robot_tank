import pytest

from robot_brain.providers.openai_compatible import OpenAICompatibleProvider
from robot_brain.providers.openai_compatible import _extract_content


def test_openai_provider_requires_api_key() -> None:
    provider = OpenAICompatibleProvider(api_key=None)
    with pytest.raises(RuntimeError):
        provider.complete(prompt="x", user_input="y", context=[], temperature=0.0)


def test_extract_content_from_chat_response() -> None:
    response_data = {"choices": [{"message": {"content": "hello"}}]}
    assert _extract_content(response_data) == "hello"
