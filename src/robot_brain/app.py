"""Application bootstrap wiring."""

from __future__ import annotations

from robot_brain.audit import JsonlAuditSink
from robot_brain.audit import SQLiteAuditSink
from robot_brain.config import RuntimeConfig
from robot_brain.engine import RobotBrainEngine
from robot_brain.emergency_stop import EmergencyStopLatch
from robot_brain.executors.freenove_placeholder import FreenovePlaceholderExecutor
from robot_brain.executors.mock import MockExecutor
from robot_brain.memory import RollingMemoryStore
from robot_brain.prompt_registry import PromptRegistry
from robot_brain.providers.fallback import FallbackProviderChain
from robot_brain.providers.local_rule_based import LocalRuleBasedProvider
from robot_brain.providers.ollama import OllamaProvider
from robot_brain.providers.openai_compatible import OpenAICompatibleProvider
from robot_brain.robot_profile import get_robot_profile
from robot_brain.services.classifier import IntentClassifierService
from robot_brain.services.command_generation import CommandGenerationService
from robot_brain.services.smalltalk import SmalltalkService
from robot_brain.structured_logging import build_json_logger


def build_engine_and_registry(config: RuntimeConfig) -> tuple[RobotBrainEngine, PromptRegistry]:
    registry = PromptRegistry("prompts")
    registry.load()
    logger = build_json_logger()

    provider = build_provider(config)
    classifier = IntentClassifierService(
        provider=provider, prompt_registry=registry, temperature=config.temperature
    )
    generator = CommandGenerationService(
        provider=provider, prompt_registry=registry, temperature=config.temperature
    )
    smalltalk = SmalltalkService(
        provider=provider, prompt_registry=registry, temperature=config.temperature
    )

    sinks = [JsonlAuditSink(config.audit_jsonl_path)]
    if config.audit_sqlite_enabled:
        sinks.append(SQLiteAuditSink(config.audit_sqlite_path))

    emergency_latch = EmergencyStopLatch()
    profile_id = config.robot_profile_id
    if config.freenove_placeholder_enabled and profile_id == "default":
        profile_id = config.freenove_pin_profile
    robot_profile = get_robot_profile(profile_id)
    engine = RobotBrainEngine(
        classifier=classifier,
        command_generator=generator,
        smalltalk=smalltalk,
        executor=build_executor(config, logger=logger),
        memory=RollingMemoryStore(max_messages=config.max_history_messages),
        audit_sinks=sinks,
        emergency_latch=emergency_latch,
        robot_profile=robot_profile,
        logger=logger,
    )
    return engine, registry


def build_provider(config: RuntimeConfig):
    primary_kind = config.provider_kind.strip().lower()
    primary = _build_single_provider(primary_kind, config)
    if not config.provider_fallback_enabled:
        return primary

    fallback_kind = config.provider_fallback_kind.strip().lower()
    if fallback_kind == primary_kind:
        return primary

    fallback = _build_single_provider(fallback_kind, config)
    return FallbackProviderChain(
        providers=[(primary_kind, primary), (fallback_kind, fallback)]
    )


def _build_single_provider(provider_kind: str, config: RuntimeConfig):
    if provider_kind == "ollama":
        return OllamaProvider(
            base_url=config.ollama_base_url,
            model=config.ollama_model,
            timeout_seconds=config.provider_timeout_seconds,
        )
    if provider_kind == "openai":
        return OpenAICompatibleProvider(
            base_url=config.openai_base_url,
            api_key=config.openai_api_key,
            model=config.openai_model,
            timeout_seconds=config.provider_timeout_seconds,
        )
    return LocalRuleBasedProvider()


def build_executor(config: RuntimeConfig, *, logger):
    if config.freenove_placeholder_enabled:
        return FreenovePlaceholderExecutor(
            pin_profile=config.freenove_pin_profile,
            pwm_min=config.freenove_pwm_min,
            pwm_max=config.freenove_pwm_max,
            logger=logger,
        )
    return MockExecutor()
