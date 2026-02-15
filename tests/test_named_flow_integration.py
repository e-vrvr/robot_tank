from __future__ import annotations

import io
import json
import logging
from pathlib import Path

from robot_brain.cli import RobotBrainCLI
from robot_brain.engine import RobotBrainEngine
from robot_brain.executors.freenove_placeholder import FreenovePlaceholderExecutor
from robot_brain.memory import RollingMemoryStore
from robot_brain.prompt_registry import PromptRegistry
from robot_brain.providers.local_rule_based import LocalRuleBasedProvider
from robot_brain.robot_identity import RobotIdentityStore
from robot_brain.services.classifier import IntentClassifierService
from robot_brain.services.command_generation import CommandGenerationService
from robot_brain.services.smalltalk import SmalltalkService
from robot_brain.structured_logging import JsonFormatter


def test_named_robot_flow_generates_valid_commands_and_logs_steps(tmp_path: Path) -> None:
    prompt_dir = tmp_path / "prompts"
    prompt_dir.mkdir(parents=True, exist_ok=True)
    _write_prompt(prompt_dir / "intent_classification.md", "intent_classification", "INTENT_CLASSIFICATION")
    _write_prompt(prompt_dir / "command_generation.md", "command_generation", "COMMAND_GENERATION")
    _write_prompt(prompt_dir / "fix_invalid_json.md", "fix_invalid_json", "FIX_INVALID_JSON")
    _write_prompt(prompt_dir / "smalltalk_response.md", "smalltalk_response", "SMALLTALK")

    registry = PromptRegistry(prompt_dir)
    registry.load()
    provider = LocalRuleBasedProvider()

    logger_stream = io.StringIO()
    logger = logging.getLogger("test_named_flow_logger")
    logger.handlers = []
    logger.propagate = False
    handler = logging.StreamHandler(logger_stream)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

    sink = _InMemoryAuditSink()
    engine = RobotBrainEngine(
        classifier=IntentClassifierService(provider=provider, prompt_registry=registry),
        command_generator=CommandGenerationService(provider=provider, prompt_registry=registry),
        smalltalk=SmalltalkService(provider=provider, prompt_registry=registry),
        executor=FreenovePlaceholderExecutor(
            pin_profile="freenove_tank_default",
            pwm_min=0.2,
            pwm_max=0.8,
            logger=logger,
        ),
        memory=RollingMemoryStore(max_messages=10),
        audit_sinks=[sink],
        logger=logger,
    )

    identity = RobotIdentityStore(tmp_path / "robot_identity.json", default_name="tank")
    output = _InMemoryOutput()
    cli = RobotBrainCLI(
        input_adapter=_UnusedInput(),
        output_adapter=output,
        engine=engine,
        prompt_registry=registry,
        robot_identity_store=identity,
        session_id="session-integration",
        dry_run_default=True,
        logger=logger,
    )

    keep_running = cli.handle_input(
        "Hey tank, how are you today? move forward 15cm then turn right 90"
    )
    assert keep_running is True
    assert any("execution" in msg for msg in output.messages)
    assert any(msg.startswith("Actions:") for msg in output.messages)

    assert len(sink.records) == 1
    record = sink.records[0]
    assert record["classification_result"] == "MIXED"
    assert record["validation_outcome"]["is_valid"] is True
    assert record["produced_json"]["type"] == "COMMAND_LIST"
    commands = record["produced_json"]["commands"]
    assert commands[0]["cmd"] == "MOVE"
    assert commands[1]["cmd"] == "TURN"

    payloads = [json.loads(line) for line in logger_stream.getvalue().splitlines() if line.strip()]
    events = [payload.get("event") for payload in payloads]
    assert "incoming_input_received" in events
    assert "wake_phrase_processed" in events
    assert "parsed_command_list" in events
    assert "command_validation_result" in events
    assert "execution_summary" in events


def _write_prompt(path: Path, prompt_id: str, body: str) -> None:
    path.write_text(
        f"---\nid: {prompt_id}\nversion: v1\n---\n{body}\n",
        encoding="utf-8",
    )


class _InMemoryAuditSink:
    def __init__(self) -> None:
        self.records: list[dict[str, object]] = []

    def write(self, record: dict[str, object]) -> None:
        self.records.append(record)


class _InMemoryOutput:
    def __init__(self) -> None:
        self.messages: list[str] = []

    def write(self, message: str) -> None:
        self.messages.append(message)


class _UnusedInput:
    def read(self) -> str:
        raise NotImplementedError
