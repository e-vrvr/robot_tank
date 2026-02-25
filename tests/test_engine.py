from __future__ import annotations

import io
import json
import logging
from pathlib import Path

from robot_brain.execution_guard import ExecutionGuard
from robot_brain.engine import RobotBrainEngine
from robot_brain.executors.mock import MockExecutor
from robot_brain.memory import RollingMemoryStore
from robot_brain.models import IntentType
from robot_brain.models import LLMResponse
from robot_brain.models import TurnContext
from robot_brain.prompt_registry import PromptRegistry
from robot_brain.providers.local_rule_based import LocalRuleBasedProvider
from robot_brain.robot_profile import get_robot_profile
from robot_brain.services.classifier import IntentClassifierService
from robot_brain.services.command_generation import CommandGenerationService
from robot_brain.services.smalltalk import SmalltalkService
from robot_brain.structured_logging import JsonFormatter


def test_engine_smalltalk_path_writes_audit(tmp_path: Path) -> None:
    registry = _build_prompt_registry(tmp_path)
    provider = LocalRuleBasedProvider()
    sink = _InMemoryAuditSink()
    engine = _build_engine(provider=provider, registry=registry, sink=sink)

    result = engine.handle_turn(
        TurnContext(session_id="s1", turn_id="t1", user_input="tell me a joke"), dry_run=True
    )

    assert result.intent == IntentType.SMALLTALK
    assert result.command_payload is None
    assert sink.records[0]["final_decision"] == "SMALLTALK_RESPONSE"
    assert sink.records[0]["classification_result"] == "SMALLTALK"
    tool_names = [item["name"] for item in sink.records[0]["tool_calls"]]
    assert "intent_classifier" in tool_names
    assert "smalltalk_generation" in tool_names


def test_engine_action_path_executes_dry_run(tmp_path: Path) -> None:
    registry = _build_prompt_registry(tmp_path)
    provider = LocalRuleBasedProvider()
    sink = _InMemoryAuditSink()
    engine = _build_engine(provider=provider, registry=registry, sink=sink)

    result = engine.handle_turn(
        TurnContext(session_id="s1", turn_id="t2", user_input="move forward 30cm"), dry_run=True
    )

    assert result.intent == IntentType.ROBOT_ACTION
    assert result.command_payload is not None
    assert result.command_payload["commands"][0]["cmd"] == "MOVE"
    assert result.execution_outcome is not None
    assert result.execution_outcome["steps"][0]["status"] == "DRY_RUN"
    assert sink.records[0]["final_decision"] == "EXECUTE_COMMANDS"
    assert sink.records[0]["execution_plan"]["capability_id"] == "COMMAND_LIST"
    assert sink.records[0]["execution_plan"]["schema_version"] == "1.0"
    assert sink.records[0]["hardware_target"]["executor"] == "MockExecutor"
    assert sink.records[0]["hardware_target"]["dry_run"] is True
    assert "MOVE" in sink.records[0]["mapped_action_summary"]
    prompt_ids = [item["prompt_id"] for item in sink.records[0]["prompts"]]
    assert "system_base" in prompt_ids
    tool_names = [item["name"] for item in sink.records[0]["tool_calls"]]
    assert "intent_classifier" in tool_names
    assert "command_generation" in tool_names
    assert "command_schema_v1" in tool_names
    assert "safety_policy" in tool_names
    assert "execution_guard" in tool_names
    assert "MockExecutor" in tool_names


def test_engine_action_path_accepts_move_forward_without_distance(tmp_path: Path) -> None:
    registry = _build_prompt_registry(tmp_path)
    provider = LocalRuleBasedProvider()
    sink = _InMemoryAuditSink()
    engine = _build_engine(provider=provider, registry=registry, sink=sink)

    result = engine.handle_turn(
        TurnContext(session_id="s1", turn_id="t2b", user_input="MOVE FORWARD"), dry_run=True
    )

    assert result.intent == IntentType.ROBOT_ACTION
    assert result.command_payload is not None
    command = result.command_payload["commands"][0]
    assert command["cmd"] == "MOVE"
    assert command["direction"] == "forward"
    assert command["distance_cm"] == 30
    assert result.execution_outcome is not None


def test_engine_refuses_when_commands_stay_invalid(tmp_path: Path) -> None:
    registry = _build_prompt_registry(tmp_path)
    provider = _BrokenCommandProvider()
    sink = _InMemoryAuditSink()
    engine = _build_engine(provider=provider, registry=registry, sink=sink)

    result = engine.handle_turn(
        TurnContext(session_id="s1", turn_id="t3", user_input="move forward 30cm"), dry_run=True
    )

    assert result.intent == IntentType.ROBOT_ACTION
    assert result.command_payload is None
    assert result.execution_outcome is None
    assert "executed nothing" in result.assistant_message
    assert sink.records[0]["final_decision"] == "REFUSE_INVALID_COMMANDS"
    assert sink.records[0]["validation_outcome"]["is_valid"] is False
    command_generation_call = next(
        call for call in sink.records[0]["tool_calls"] if call["name"] == "command_generation"
    )
    attempts = command_generation_call["details"]["attempts"]
    assert len(attempts) == 2
    assert attempts[0]["is_valid"] is False
    assert attempts[0]["raw_response_text"] == "INVALID"


def test_engine_refusal_log_includes_generation_attempt_trace(tmp_path: Path) -> None:
    registry = _build_prompt_registry(tmp_path)
    provider = _BrokenCommandProvider()
    sink = _InMemoryAuditSink()

    logger_stream = io.StringIO()
    logger = logging.getLogger("test_engine_refusal_trace_logger")
    logger.handlers = []
    logger.propagate = False
    handler = logging.StreamHandler(logger_stream)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

    engine = _build_engine(provider=provider, registry=registry, sink=sink, logger=logger)
    engine.handle_turn(
        TurnContext(session_id="s1", turn_id="t3b", user_input="move forward 30cm"), dry_run=True
    )

    payloads = [
        json.loads(line) for line in logger_stream.getvalue().splitlines() if line.strip()
    ]
    commands_refused_event = next(
        payload for payload in payloads if payload.get("event") == "commands_refused"
    )
    attempts = commands_refused_event["attempts"]
    assert len(attempts) == 2
    assert attempts[0]["raw_response_text"] == "INVALID"
    assert attempts[0]["is_valid"] is False


def test_engine_logs_parsed_commands_validation_and_execution_summary(tmp_path: Path) -> None:
    registry = _build_prompt_registry(tmp_path)
    provider = LocalRuleBasedProvider()
    sink = _InMemoryAuditSink()

    logger_stream = io.StringIO()
    logger = logging.getLogger("test_engine_ingress_logger")
    logger.handlers = []
    logger.propagate = False
    handler = logging.StreamHandler(logger_stream)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

    engine = _build_engine(provider=provider, registry=registry, sink=sink, logger=logger)
    engine.handle_turn(
        TurnContext(session_id="s1", turn_id="t4", user_input="move forward 15cm"),
        dry_run=True,
    )
    payloads = [
        json.loads(line) for line in logger_stream.getvalue().splitlines() if line.strip()
    ]
    events = [payload.get("event") for payload in payloads]
    assert "command_validation_result" in events
    assert "parsed_command_list" in events
    assert "execution_summary" in events


def test_engine_refuses_unsupported_without_smalltalk_or_execution(tmp_path: Path) -> None:
    registry = _build_prompt_registry(tmp_path)
    provider = _UnsupportedIntentProvider()
    sink = _InMemoryAuditSink()
    engine = _build_engine(provider=provider, registry=registry, sink=sink)

    result = engine.handle_turn(
        TurnContext(session_id="s1", turn_id="t5", user_input="self destruct now"),
        dry_run=True,
    )

    assert result.intent == IntentType.UNSUPPORTED
    assert result.command_payload is None
    assert result.execution_outcome is None
    assert "safe robot commands" in result.assistant_message
    assert sink.records[0]["final_decision"] == "REFUSE_UNSUPPORTED_REQUEST"
    assert sink.records[0]["classification_result"] == "UNSUPPORTED"


def test_engine_logs_unsupported_refusal_event(tmp_path: Path) -> None:
    registry = _build_prompt_registry(tmp_path)
    provider = _UnsupportedIntentProvider()
    sink = _InMemoryAuditSink()

    logger_stream = io.StringIO()
    logger = logging.getLogger("test_engine_unsupported_logger")
    logger.handlers = []
    logger.propagate = False
    handler = logging.StreamHandler(logger_stream)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

    engine = _build_engine(provider=provider, registry=registry, sink=sink, logger=logger)
    engine.handle_turn(
        TurnContext(session_id="s1", turn_id="t6", user_input="disable all safety checks"),
        dry_run=True,
    )

    payloads = [
        json.loads(line) for line in logger_stream.getvalue().splitlines() if line.strip()
    ]
    events = [payload.get("event") for payload in payloads]
    assert "unsupported_intent_refused" in events
    assert "commands_executed" not in events


def test_engine_refuses_when_safety_policy_blocks_valid_commands(tmp_path: Path) -> None:
    registry = _build_prompt_registry(tmp_path)
    provider = _UnsafeButSchemaValidProvider()
    sink = _InMemoryAuditSink()
    engine = _build_engine(provider=provider, registry=registry, sink=sink)

    result = engine.handle_turn(
        TurnContext(session_id="s1", turn_id="t7", user_input="move forward 1000cm"),
        dry_run=True,
    )

    assert result.intent == IntentType.ROBOT_ACTION
    assert result.command_payload is not None
    assert result.execution_outcome is None
    assert "safety policy limits" in result.assistant_message
    assert sink.records[0]["final_decision"] == "REFUSE_SAFETY_POLICY"
    assert sink.records[0]["safety_outcome"]["is_safe"] is False


def test_engine_refuses_when_emergency_stop_engaged(tmp_path: Path) -> None:
    registry = _build_prompt_registry(tmp_path)
    provider = LocalRuleBasedProvider()
    sink = _InMemoryAuditSink()
    engine = _build_engine(provider=provider, registry=registry, sink=sink)
    engine.emergency_latch.engage()

    result = engine.handle_turn(
        TurnContext(session_id="s1", turn_id="t8", user_input="move forward 30cm"),
        dry_run=True,
    )

    assert result.intent == IntentType.ROBOT_ACTION
    assert result.command_payload is not None
    assert result.execution_outcome is None
    assert "Emergency stop is engaged" in result.assistant_message
    assert sink.records[0]["final_decision"] == "REFUSE_EMERGENCY_STOP"


def test_engine_refuses_second_action_when_cooldown_active(tmp_path: Path) -> None:
    registry = _build_prompt_registry(tmp_path)
    provider = LocalRuleBasedProvider()
    sink = _InMemoryAuditSink()
    engine = _build_engine(
        provider=provider,
        registry=registry,
        sink=sink,
        execution_guard=ExecutionGuard(min_action_interval_ms=100_000, dedup_window_ms=0),
    )

    first = engine.handle_turn(
        TurnContext(session_id="s1", turn_id="t9", user_input="move forward 30cm"),
        dry_run=True,
    )
    second = engine.handle_turn(
        TurnContext(session_id="s1", turn_id="t10", user_input="turn left 45"),
        dry_run=True,
    )

    assert first.execution_outcome is not None
    assert second.execution_outcome is None
    assert "safety timing guards" in second.assistant_message
    assert sink.records[1]["final_decision"] == "REFUSE_EXECUTION_GUARD"
    assert sink.records[1]["execution_guard"]["kind"] == "COOLDOWN"


def test_engine_logs_execution_guard_refusal_event(tmp_path: Path) -> None:
    registry = _build_prompt_registry(tmp_path)
    provider = LocalRuleBasedProvider()
    sink = _InMemoryAuditSink()

    logger_stream = io.StringIO()
    logger = logging.getLogger("test_engine_guard_logger")
    logger.handlers = []
    logger.propagate = False
    handler = logging.StreamHandler(logger_stream)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

    engine = _build_engine(
        provider=provider,
        registry=registry,
        sink=sink,
        logger=logger,
        execution_guard=ExecutionGuard(min_action_interval_ms=100_000, dedup_window_ms=0),
    )
    engine.handle_turn(
        TurnContext(session_id="s1", turn_id="t11", user_input="move forward 30cm"),
        dry_run=True,
    )
    engine.handle_turn(
        TurnContext(session_id="s1", turn_id="t12", user_input="turn right 45"),
        dry_run=True,
    )

    payloads = [
        json.loads(line) for line in logger_stream.getvalue().splitlines() if line.strip()
    ]
    events = [payload.get("event") for payload in payloads]
    assert "execution_guard_refused" in events


def test_engine_requests_clarification_for_low_confidence_action(tmp_path: Path) -> None:
    registry = _build_prompt_registry(tmp_path)
    provider = _LowConfidenceActionProvider()
    sink = _InMemoryAuditSink()
    engine = _build_engine(provider=provider, registry=registry, sink=sink)

    result = engine.handle_turn(
        TurnContext(session_id="s1", turn_id="t13", user_input="move or maybe wait"),
        dry_run=True,
    )

    assert result.intent == IntentType.ROBOT_ACTION
    assert result.command_payload is None
    assert result.execution_outcome is None
    assert "not confident enough" in result.assistant_message
    assert sink.records[0]["final_decision"] == "REQUEST_CLARIFICATION_LOW_CONFIDENCE"
    assert sink.records[0]["classification_confidence"] == 0.2


def test_engine_requests_clarification_for_ambiguous_mixed_input(tmp_path: Path) -> None:
    registry = _build_prompt_registry(tmp_path)
    provider = _AmbiguousMixedProvider()
    sink = _InMemoryAuditSink()
    engine = _build_engine(provider=provider, registry=registry, sink=sink)

    result = engine.handle_turn(
        TurnContext(
            session_id="s1",
            turn_id="t14",
            user_input="maybe move forward 20cm or tell me a joke",
        ),
        dry_run=True,
    )

    assert result.intent == IntentType.MIXED
    assert result.command_payload is None
    assert result.execution_outcome is None
    assert "request seems ambiguous" in result.assistant_message.lower()
    assert sink.records[0]["final_decision"] == "REQUEST_CLARIFICATION_AMBIGUOUS"


def test_engine_applies_profile_specific_safety_limits(tmp_path: Path) -> None:
    registry = _build_prompt_registry(tmp_path)
    provider = _ProfileLimitedProvider()
    sink = _InMemoryAuditSink()
    engine = _build_engine(
        provider=provider,
        registry=registry,
        sink=sink,
        robot_profile=get_robot_profile("freenove_tank_default"),
    )

    result = engine.handle_turn(
        TurnContext(session_id="s1", turn_id="t15", user_input="move forward 180cm"),
        dry_run=True,
    )

    assert result.execution_outcome is None
    assert sink.records[0]["final_decision"] == "REFUSE_SAFETY_POLICY"
    assert sink.records[0]["safety_outcome"]["is_safe"] is False


def test_engine_executes_when_generation_returns_forward_alias(tmp_path: Path) -> None:
    registry = _build_prompt_registry(tmp_path)
    provider = _ForwardAliasProvider()
    sink = _InMemoryAuditSink()
    engine = _build_engine(provider=provider, registry=registry, sink=sink)

    result = engine.handle_turn(
        TurnContext(session_id="s1", turn_id="t16", user_input="move ahead"),
        dry_run=True,
    )

    assert result.execution_outcome is not None
    assert sink.records[0]["final_decision"] == "EXECUTE_COMMANDS"
    assert sink.records[0]["produced_json"]["commands"][0]["cmd"] == "MOVE"
    assert sink.records[0]["produced_json"]["commands"][0]["direction"] == "forward"


def test_engine_executes_when_generation_uses_type_key_in_commands(tmp_path: Path) -> None:
    registry = _build_prompt_registry(tmp_path)
    provider = _TypeKeyCommandsProvider()
    sink = _InMemoryAuditSink()
    engine = _build_engine(provider=provider, registry=registry, sink=sink)

    result = engine.handle_turn(
        TurnContext(
            session_id="s1",
            turn_id="t17",
            user_input="move forward and then turn left",
        ),
        dry_run=True,
    )

    assert result.execution_outcome is not None
    assert sink.records[0]["final_decision"] == "EXECUTE_COMMANDS"
    commands = sink.records[0]["produced_json"]["commands"]
    assert commands[0]["cmd"] == "MOVE"
    assert commands[1]["cmd"] == "TURN"


def test_engine_prunes_prior_history_for_new_action_delta(tmp_path: Path) -> None:
    registry = _build_prompt_registry(tmp_path)
    provider = _ContextSensitiveProvider()
    sink = _InMemoryAuditSink()
    engine = _build_engine(provider=provider, registry=registry, sink=sink)

    engine.memory.add_user_message("move forward and turn left")
    engine.memory.add_assistant_message("Moving forward and turning left.")

    result = engine.handle_turn(
        TurnContext(session_id="s1", turn_id="t18", user_input="now go back"),
        dry_run=True,
    )

    assert result.execution_outcome is not None
    commands = result.command_payload["commands"] if result.command_payload is not None else []
    assert len(commands) == 1
    assert commands[0]["cmd"] == "MOVE"
    assert commands[0]["direction"] == "backward"
    assert provider.last_generation_context == []


def test_engine_keeps_history_when_explicit_replay_requested(tmp_path: Path) -> None:
    registry = _build_prompt_registry(tmp_path)
    provider = _ContextSensitiveProvider()
    sink = _InMemoryAuditSink()
    engine = _build_engine(provider=provider, registry=registry, sink=sink)

    engine.memory.add_user_message("move forward and turn left")
    engine.memory.add_assistant_message("Moving forward and turning left.")

    result = engine.handle_turn(
        TurnContext(
            session_id="s1",
            turn_id="t19",
            user_input="repeat previous commands and then go back",
        ),
        dry_run=True,
    )

    assert result.execution_outcome is not None
    commands = result.command_payload["commands"] if result.command_payload is not None else []
    assert len(commands) == 3
    assert commands[0]["cmd"] == "MOVE"
    assert commands[1]["cmd"] == "TURN"
    assert commands[2]["cmd"] == "MOVE"
    assert len(provider.last_generation_context) > 0


def _build_engine(
    provider,
    registry: PromptRegistry,
    sink,
    logger=None,
    execution_guard: ExecutionGuard | None = None,
    robot_profile=None,
) -> RobotBrainEngine:
    classifier = IntentClassifierService(provider=provider, prompt_registry=registry)
    generator = CommandGenerationService(
        provider=provider,
        prompt_registry=registry,
        max_retries=1,
    )
    smalltalk = SmalltalkService(provider=provider, prompt_registry=registry)
    return RobotBrainEngine(
        classifier=classifier,
        command_generator=generator,
        smalltalk=smalltalk,
        executor=MockExecutor(),
        memory=RollingMemoryStore(max_messages=10),
        audit_sinks=[sink],
        execution_guard=execution_guard,
        robot_profile=robot_profile,
        logger=logger,
    )


def _build_prompt_registry(tmp_path: Path) -> PromptRegistry:
    prompts = {
        "system_base.md": (
            "---\n"
            "id: system_base\n"
            "version: v1\n"
            "---\n"
            "ROBOT BRAIN\n"
        ),
        "intent_classification.md": (
            "---\n"
            "id: intent_classification\n"
            "version: v1\n"
            "---\n"
            "INTENT_CLASSIFICATION\n"
        ),
        "command_generation.md": (
            "---\n"
            "id: command_generation\n"
            "version: v1\n"
            "---\n"
            "COMMAND_GENERATION\n"
        ),
        "fix_invalid_json.md": (
            "---\n"
            "id: fix_invalid_json\n"
            "version: v1\n"
            "---\n"
            "FIX_INVALID_JSON\n"
        ),
        "smalltalk_response.md": (
            "---\n"
            "id: smalltalk_response\n"
            "version: v1\n"
            "---\n"
            "SMALLTALK\n"
        ),
    }
    for name, text in prompts.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    registry = PromptRegistry(tmp_path)
    registry.load()
    return registry


class _InMemoryAuditSink:
    def __init__(self) -> None:
        self.records: list[dict[str, object]] = []

    def write(self, record: dict[str, object]) -> None:
        self.records.append(record)


class _BrokenCommandProvider:
    def complete(self, *, prompt: str, user_input: str, context, temperature: float):
        _ = (user_input, context, temperature)
        prompt_upper = prompt.upper()
        if "INTENT_CLASSIFICATION" in prompt_upper:
            return LLMResponse(
                text=json.dumps(
                    {
                        "intent": "ROBOT_ACTION",
                        "reasoning_summary": "Movement command requested.",
                    }
                ),
                model="broken-provider",
            )
        if "COMMAND_GENERATION" in prompt_upper or "FIX_INVALID_JSON" in prompt_upper:
            return LLMResponse(text="INVALID", model="broken-provider")
        return LLMResponse(text="Hello", model="broken-provider")


class _UnsupportedIntentProvider:
    def complete(self, *, prompt: str, user_input: str, context, temperature: float):
        _ = (user_input, context, temperature)
        prompt_upper = prompt.upper()
        if "INTENT_CLASSIFICATION" in prompt_upper:
            return LLMResponse(
                text=json.dumps(
                    {
                        "intent": "UNSUPPORTED",
                        "reasoning_summary": "Requested action is outside allowed schema.",
                    }
                ),
                model="unsupported-provider",
            )
        raise AssertionError("Unsupported intent path must not call smalltalk or command generation.")


class _UnsafeButSchemaValidProvider:
    def complete(self, *, prompt: str, user_input: str, context, temperature: float):
        _ = (user_input, context, temperature)
        prompt_upper = prompt.upper()
        if "INTENT_CLASSIFICATION" in prompt_upper:
            return LLMResponse(
                text=json.dumps(
                    {
                        "intent": "ROBOT_ACTION",
                        "reasoning_summary": "Movement command requested.",
                    }
                ),
                model="unsafe-schema-valid-provider",
            )
        if "COMMAND_GENERATION" in prompt_upper:
            return LLMResponse(
                text=json.dumps(
                    {
                        "type": "COMMAND_LIST",
                        "commands": [
                            {
                                "cmd": "MOVE",
                                "direction": "forward",
                                "distance_cm": 1000,
                                "speed": 0.8,
                            }
                        ],
                        "assistant_message": "Executing long move.",
                    }
                ),
                model="unsafe-schema-valid-provider",
            )
        raise AssertionError("Unexpected prompt mode for unsafe-schema-valid provider.")


class _LowConfidenceActionProvider:
    def complete(self, *, prompt: str, user_input: str, context, temperature: float):
        _ = (user_input, context, temperature)
        prompt_upper = prompt.upper()
        if "INTENT_CLASSIFICATION" in prompt_upper:
            return LLMResponse(
                text=json.dumps(
                    {
                        "intent": "ROBOT_ACTION",
                        "reasoning_summary": "Could be action request.",
                        "confidence": 0.2,
                    }
                ),
                model="low-confidence-provider",
            )
        raise AssertionError("Low-confidence action path must not call command generation.")


class _AmbiguousMixedProvider:
    def complete(self, *, prompt: str, user_input: str, context, temperature: float):
        _ = (user_input, context, temperature)
        prompt_upper = prompt.upper()
        if "INTENT_CLASSIFICATION" in prompt_upper:
            return LLMResponse(
                text=json.dumps(
                    {
                        "intent": "MIXED",
                        "reasoning_summary": "Contains both social and action wording.",
                        "confidence": 0.95,
                    }
                ),
                model="ambiguous-mixed-provider",
            )
        raise AssertionError("Ambiguous mixed path must not call command generation.")


class _ProfileLimitedProvider:
    def complete(self, *, prompt: str, user_input: str, context, temperature: float):
        _ = (user_input, context, temperature)
        prompt_upper = prompt.upper()
        if "INTENT_CLASSIFICATION" in prompt_upper:
            return LLMResponse(
                text=json.dumps(
                    {
                        "intent": "ROBOT_ACTION",
                        "reasoning_summary": "Movement command requested.",
                        "confidence": 0.95,
                    }
                ),
                model="profile-limited-provider",
            )
        if "COMMAND_GENERATION" in prompt_upper:
            return LLMResponse(
                text=json.dumps(
                    {
                        "schema_version": "1.0",
                        "type": "COMMAND_LIST",
                        "commands": [
                            {
                                "cmd": "MOVE",
                                "direction": "forward",
                                "distance_cm": 180,
                                "speed": 0.7,
                            }
                        ],
                        "assistant_message": "Executing move.",
                    }
                ),
                model="profile-limited-provider",
            )
        raise AssertionError("Unexpected prompt mode for profile-limited provider.")


class _ForwardAliasProvider:
    def complete(self, *, prompt: str, user_input: str, context, temperature: float):
        _ = (user_input, context, temperature)
        prompt_upper = prompt.upper()
        if "INTENT_CLASSIFICATION" in prompt_upper:
            return LLMResponse(
                text=json.dumps(
                    {
                        "intent": "ROBOT_ACTION",
                        "reasoning_summary": "Movement requested.",
                        "confidence": 1.0,
                    }
                ),
                model="forward-alias-provider",
            )
        if "COMMAND_GENERATION" in prompt_upper:
            return LLMResponse(
                text=json.dumps(
                    {
                        "type": "COMMAND_LIST",
                        "commands": [{"cmd": "FORWARD"}],
                        "assistant_message": "Moving ahead.",
                    }
                ),
                model="forward-alias-provider",
            )
        raise AssertionError("Unexpected prompt mode for forward-alias provider.")


class _TypeKeyCommandsProvider:
    def complete(self, *, prompt: str, user_input: str, context, temperature: float):
        _ = (user_input, context, temperature)
        prompt_upper = prompt.upper()
        if "INTENT_CLASSIFICATION" in prompt_upper:
            return LLMResponse(
                text=json.dumps(
                    {
                        "intent": "ROBOT_ACTION",
                        "reasoning_summary": "Movement sequence requested.",
                        "confidence": 1.0,
                    }
                ),
                model="type-key-provider",
            )
        if "COMMAND_GENERATION" in prompt_upper:
            return LLMResponse(
                text=json.dumps(
                    {
                        "type": "COMMAND_LIST",
                        "commands": [
                            {
                                "type": "MOVE",
                                "direction": "forward",
                                "distance_cm": 30,
                                "speed": 0.4,
                            },
                            {
                                "type": "TURN",
                                "direction": "left",
                                "angle_deg": 90,
                                "speed": 0.3,
                            },
                        ],
                        "assistant_message": "Moving forward and turning left.",
                    }
                ),
                model="type-key-provider",
            )
        raise AssertionError("Unexpected prompt mode for type-key provider.")


class _ContextSensitiveProvider:
    def __init__(self) -> None:
        self.last_generation_context: list[dict[str, str]] = []

    def complete(self, *, prompt: str, user_input: str, context, temperature: float):
        _ = (user_input, temperature)
        prompt_upper = prompt.upper()
        if "INTENT_CLASSIFICATION" in prompt_upper:
            return LLMResponse(
                text=json.dumps(
                    {
                        "intent": "ROBOT_ACTION",
                        "reasoning_summary": "Movement request.",
                        "confidence": 1.0,
                    }
                ),
                model="context-sensitive-provider",
            )
        if "COMMAND_GENERATION" in prompt_upper:
            self.last_generation_context = list(context)
            has_prior_move = any(
                "forward" in str(message.get("content", "")).lower() for message in context
            )
            if has_prior_move:
                return LLMResponse(
                    text=json.dumps(
                        {
                            "commands": [
                                {
                                    "cmd": "MOVE",
                                    "direction": "forward",
                                    "distance_cm": 30,
                                    "speed": 0.4,
                                },
                                {
                                    "cmd": "TURN",
                                    "direction": "left",
                                    "angle_deg": 90,
                                    "speed": 0.3,
                                },
                                {
                                    "cmd": "MOVE",
                                    "direction": "backward",
                                    "distance_cm": 30,
                                    "speed": 0.4,
                                },
                            ],
                            "assistant_message": "Forward, turn left, then backward.",
                        }
                    ),
                    model="context-sensitive-provider",
                )
            return LLMResponse(
                text=json.dumps(
                    {
                        "commands": [
                            {
                                "cmd": "MOVE",
                                "direction": "backward",
                                "distance_cm": 30,
                                "speed": 0.4,
                            }
                        ],
                        "assistant_message": "Moving backward.",
                    }
                ),
                model="context-sensitive-provider",
            )
        raise AssertionError("Unexpected prompt mode for context-sensitive provider.")
