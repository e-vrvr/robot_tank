from robot_brain.app import build_provider
from robot_brain.config import RuntimeConfig
from robot_brain.providers.local_rule_based import LocalRuleBasedProvider
from robot_brain.providers.ollama import OllamaProvider
from robot_brain.providers.openai_compatible import OpenAICompatibleProvider


def test_build_provider_local_mode() -> None:
    config = RuntimeConfig(provider_kind="local")
    provider = build_provider(config)
    assert isinstance(provider, LocalRuleBasedProvider)


def test_build_provider_ollama_mode() -> None:
    config = RuntimeConfig(
        provider_kind="ollama",
        ollama_base_url="http://localhost:11434",
        ollama_model="llama3.1:8b",
    )
    provider = build_provider(config)
    assert isinstance(provider, OllamaProvider)
    assert provider.base_url == "http://localhost:11434"
    assert provider.model == "llama3.1:8b"


def test_build_provider_openai_mode() -> None:
    config = RuntimeConfig(
        provider_kind="openai",
        openai_base_url="https://example.local",
        openai_model="model-x",
        openai_api_key="test-key",
    )
    provider = build_provider(config)
    assert isinstance(provider, OpenAICompatibleProvider)
    assert provider.base_url == "https://example.local"
    assert provider.model == "model-x"
