import io
import json
import logging
from types import SimpleNamespace

from robot_brain.cli import RobotBrainCLI
from robot_brain.engine import TurnResult
from robot_brain.models import IntentType
from robot_brain.providers.fallback import FallbackProviderChain
from robot_brain.structured_logging import JsonFormatter


def test_cli_help_command() -> None:
    cli, _, output, _, _ = _build_cli()
    keep_running = cli.handle_input("/help")
    assert keep_running is True
    assert "Available commands" in output.messages[-1]
    assert "/hardware-status" in output.messages[-1]


def test_cli_reload_prompts_command() -> None:
    cli, _, output, registry, _ = _build_cli()
    keep_running = cli.handle_input("/reload-prompts")
    assert keep_running is True
    assert registry.reload_called is True
    assert output.messages[-1] == "Prompts reloaded."


def test_cli_quit_command() -> None:
    cli, _, output, _, _ = _build_cli()
    keep_running = cli.handle_input("/quit")
    assert keep_running is False
    assert output.messages[-1] == "Bye."


def test_cli_hardware_status_command() -> None:
    cli, _, output, _, _ = _build_cli()
    keep_running = cli.handle_input("/hardware-status")
    assert keep_running is True
    assert "executor=_FakeExecutor" in output.messages[-1]
    assert "profile=freenove_tank_default" in output.messages[-1]
    assert "robot_profile=default" in output.messages[-1]
    assert "provider=_FakeProvider" in output.messages[-1]
    assert "provider_healthy=true" in output.messages[-1]
    assert "estop=false" in output.messages[-1]
    assert "dry_run_default=true" in output.messages[-1]


def test_cli_normal_input_calls_engine_and_prints_actions() -> None:
    cli, engine, output, _, _ = _build_cli()
    keep_running = cli.handle_input("move forward 30cm")
    assert keep_running is True
    assert engine.last_dry_run is True
    assert engine.last_user_input == "move forward 30cm"
    assert "Actions:" in output.messages[-1]


def test_cli_robot_name_commands() -> None:
    cli, _, output, _, identity = _build_cli()
    keep_running = cli.handle_input("/robot-name")
    assert keep_running is True
    assert output.messages[-1] == "Robot name: tank"

    keep_running = cli.handle_input("/set-robot-name buster")
    assert keep_running is True
    assert output.messages[-1] == "Robot name updated to: buster"
    assert identity.get_name() == "buster"


def test_cli_wake_phrase_is_stripped_before_engine_turn() -> None:
    cli, engine, _, _, _ = _build_cli()
    keep_running = cli.handle_input("Hey tank, move forward 15cm")
    assert keep_running is True
    assert engine.last_user_input == "move forward 15cm"


def test_cli_wake_phrase_without_command_prompts_for_clarification() -> None:
    cli, engine, output, _, _ = _build_cli()
    keep_running = cli.handle_input("Hey tank")
    assert keep_running is True
    assert output.messages[-1] == "Yes, tank?"
    assert engine.last_user_input is None


def test_cli_set_robot_name_usage_validation() -> None:
    cli, _, output, _, _ = _build_cli()
    keep_running = cli.handle_input("/set-robot-name")
    assert keep_running is True
    assert output.messages[-1] == "Usage: /set-robot-name <name>"


def test_cli_robot_name_update_logs_meta_event() -> None:
    logger_stream = io.StringIO()
    logger = logging.getLogger("test_cli_name_logger")
    logger.handlers = []
    logger.propagate = False
    handler = logging.StreamHandler(logger_stream)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

    cli, _, _, _, _ = _build_cli(logger=logger)
    cli.handle_input("/set-robot-name rover")

    lines = [line for line in logger_stream.getvalue().splitlines() if line.strip()]
    payloads = [json.loads(line) for line in lines]
    assert any(item.get("event") == "robot_name_updated" for item in payloads)
    assert any(item.get("robot_name") == "rover" for item in payloads)


def test_cli_estop_commands_toggle_latch() -> None:
    cli, engine, output, _, _ = _build_cli()
    keep_running = cli.handle_input("/estop")
    assert keep_running is True
    assert output.messages[-1] == "Emergency stop engaged. Action execution is now blocked."
    assert engine.emergency_latch.engaged is True

    keep_running = cli.handle_input("/estop-release")
    assert keep_running is True
    assert output.messages[-1] == "Emergency stop released. Action execution is enabled."
    assert engine.emergency_latch.engaged is False


def test_cli_replay_usage_validation() -> None:
    cli, _, output, _, _ = _build_cli()
    keep_running = cli.handle_input("/replay")
    assert keep_running is True
    assert output.messages[-1] == "Usage: /replay <turn_id>"


def test_cli_replay_calls_service_and_prints_outcome() -> None:
    cli, _, output, _, _ = _build_cli(replay_service=_FakeReplayService())
    keep_running = cli.handle_input("/replay turn-0002")
    assert keep_running is True
    assert output.messages[-2] == "Replay executed in dry-run mode."
    assert "Replay execution outcome" in output.messages[-1]


def test_cli_trace_usage_validation() -> None:
    cli, _, output, _, _ = _build_cli()
    keep_running = cli.handle_input("/trace maybe")
    assert keep_running is True
    assert output.messages[-1] == "Usage: /trace on|off"


def test_cli_trace_toggle_and_trace_last_output() -> None:
    cli, _, output, _, _ = _build_cli()
    assert cli.handle_input("/trace-last") is True
    assert output.messages[-1] == "No trace captured yet."

    assert cli.handle_input("/trace on") is True
    assert output.messages[-1] == "Trace enabled."
    assert cli.handle_input("move forward 30cm") is True
    assert any(message.startswith("[trace] ") for message in output.messages)

    assert cli.handle_input("/trace-last") is True
    assert '"turn_id"' in output.messages[-1]
    assert '"normalized_input"' in output.messages[-1]

    assert cli.handle_input("/trace off") is True
    assert output.messages[-1] == "Trace disabled."


def test_cli_hardware_status_includes_provider_chain_summary() -> None:
    cli, engine, output, _, _ = _build_cli()
    engine.classifier.provider = FallbackProviderChain(
        providers=[
            ("primary", _FakeUnhealthyProvider()),
            ("secondary", _FakeProvider()),
        ]
    )
    keep_running = cli.handle_input("/hardware-status")
    assert keep_running is True
    assert "provider=FallbackProviderChain" in output.messages[-1]
    assert "provider_chain=primary:down,secondary:up" in output.messages[-1]


def test_cli_logs_incoming_input_and_wake_phrase_events() -> None:
    logger_stream = io.StringIO()
    logger = logging.getLogger("test_cli_ingress_logger")
    logger.handlers = []
    logger.propagate = False
    handler = logging.StreamHandler(logger_stream)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

    cli, _, _, _, _ = _build_cli(logger=logger)
    cli.handle_input("Hey tank, move forward 15cm")

    lines = [line for line in logger_stream.getvalue().splitlines() if line.strip()]
    payloads = [json.loads(line) for line in lines]
    events = [item.get("event") for item in payloads]
    assert "incoming_input_received" in events
    assert "wake_phrase_processed" in events


class _FakeInput:
    def __init__(self) -> None:
        self.inputs = []

    def read(self) -> str:
        if self.inputs:
            return self.inputs.pop(0)
        return "/quit"


class _FakeOutput:
    def __init__(self) -> None:
        self.messages: list[str] = []

    def write(self, message: str) -> None:
        self.messages.append(message)


class _FakeEngine:
    def __init__(self) -> None:
        self.last_dry_run = None
        self.last_user_input = None
        self.executor = _FakeExecutor()
        self.emergency_latch = _FakeEmergencyLatch()
        self.classifier = _FakeClassifier()
        self.robot_profile = _FakeRobotProfile()

    def handle_turn(self, turn, *, dry_run: bool):
        self.last_user_input = turn.user_input
        self.last_dry_run = dry_run
        return TurnResult(
            assistant_message="Done.",
            intent=IntentType.ROBOT_ACTION,
            command_payload={"commands": [{"cmd": "STOP"}]},
            execution_outcome={"executed": True},
        )


class _FakeRegistry:
    def __init__(self) -> None:
        self.reload_called = False

    def reload(self) -> None:
        self.reload_called = True


class _FakeExecutor:
    pin_profile = "freenove_tank_default"


class _FakeClassifier:
    def __init__(self) -> None:
        self.provider = _FakeProvider()


class _FakeProvider:
    def healthcheck(self) -> tuple[bool, str]:
        return True, "ok"


class _FakeUnhealthyProvider:
    def healthcheck(self) -> tuple[bool, str]:
        return False, "down"


class _FakeRobotProfile:
    profile_id = "default"


class _FakeEmergencyLatch:
    def __init__(self) -> None:
        self.engaged = False

    def engage(self) -> None:
        self.engaged = True

    def release(self) -> None:
        self.engaged = False


class _FakeIdentityStore:
    def __init__(self) -> None:
        self._name = "tank"

    def get_name(self) -> str:
        return self._name

    def set_name(self, name: str) -> None:
        self._name = name


class _FakeReplayService:
    def replay_turn(self, turn_id: str):
        _ = turn_id
        return SimpleNamespace(
            message="Replay executed in dry-run mode.",
            execution_outcome={"executed": True, "dry_run": True},
        )


def _build_cli(logger=None, replay_service=None):
    input_adapter = _FakeInput()
    output_adapter = _FakeOutput()
    engine = _FakeEngine()
    registry = _FakeRegistry()
    identity = _FakeIdentityStore()
    cli = RobotBrainCLI(
        input_adapter=input_adapter,
        output_adapter=output_adapter,
        engine=engine,
        prompt_registry=registry,
        robot_identity_store=identity,
        replay_service=replay_service,
        session_id="session-test",
        dry_run_default=True,
        logger=logger,
    )
    return cli, engine, output_adapter, registry, identity
