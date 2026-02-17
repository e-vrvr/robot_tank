from robot_brain.app import build_executor
from robot_brain.app import build_provider
from robot_brain.config import RuntimeConfig
from robot_brain.executors.freenove_placeholder import FreenovePlaceholderExecutor
from robot_brain.executors.mock import MockExecutor
from robot_brain.providers.fallback import FallbackProviderChain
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
    assert isinstance(provider, FallbackProviderChain)
    assert provider.providers[0][0] == "ollama"
    assert isinstance(provider.providers[0][1], OllamaProvider)
    assert provider.providers[1][0] == "local"
    assert isinstance(provider.providers[1][1], LocalRuleBasedProvider)


def test_build_provider_openai_mode() -> None:
    config = RuntimeConfig(
        provider_kind="openai",
        openai_base_url="https://example.local",
        openai_model="model-x",
        openai_api_key="test-key",
    )
    provider = build_provider(config)
    assert isinstance(provider, FallbackProviderChain)
    assert provider.providers[0][0] == "openai"
    assert isinstance(provider.providers[0][1], OpenAICompatibleProvider)
    assert provider.providers[1][0] == "local"
    assert isinstance(provider.providers[1][1], LocalRuleBasedProvider)


def test_build_provider_can_disable_fallback_chain() -> None:
    config = RuntimeConfig(
        provider_kind="ollama",
        provider_fallback_enabled=False,
        ollama_base_url="http://localhost:11434",
        ollama_model="llama3.1:8b",
    )
    provider = build_provider(config)
    assert isinstance(provider, OllamaProvider)


def test_build_executor_defaults_to_mock() -> None:
    config = RuntimeConfig(freenove_placeholder_enabled=False)
    executor = build_executor(config, logger=None)
    assert isinstance(executor, MockExecutor)


def test_build_executor_freenove_placeholder_mode() -> None:
    config = RuntimeConfig(
        freenove_placeholder_enabled=True,
        freenove_pin_profile="pi5_rev_a",
        freenove_pwm_min=0.25,
        freenove_pwm_max=0.75,
    )
    executor = build_executor(config, logger=None)
    assert isinstance(executor, FreenovePlaceholderExecutor)
    assert executor.pin_profile == "pi5_rev_a"
    assert executor.pwm_min == 0.25
    assert executor.pwm_max == 0.75
