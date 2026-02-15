from robot_brain.cli import RobotBrainCLI
from robot_brain.engine import TurnResult
from robot_brain.models import IntentType


def test_cli_help_command() -> None:
    cli, _, output, _ = _build_cli()
    keep_running = cli.handle_input("/help")
    assert keep_running is True
    assert "Available commands" in output.messages[-1]


def test_cli_reload_prompts_command() -> None:
    cli, _, output, registry = _build_cli()
    keep_running = cli.handle_input("/reload-prompts")
    assert keep_running is True
    assert registry.reload_called is True
    assert output.messages[-1] == "Prompts reloaded."


def test_cli_quit_command() -> None:
    cli, _, output, _ = _build_cli()
    keep_running = cli.handle_input("/quit")
    assert keep_running is False
    assert output.messages[-1] == "Bye."


def test_cli_normal_input_calls_engine_and_prints_actions() -> None:
    cli, engine, output, _ = _build_cli()
    keep_running = cli.handle_input("move forward 30cm")
    assert keep_running is True
    assert engine.last_dry_run is True
    assert "Actions:" in output.messages[-1]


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

    def handle_turn(self, turn, *, dry_run: bool):
        _ = turn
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


def _build_cli():
    input_adapter = _FakeInput()
    output_adapter = _FakeOutput()
    engine = _FakeEngine()
    registry = _FakeRegistry()
    cli = RobotBrainCLI(
        input_adapter=input_adapter,
        output_adapter=output_adapter,
        engine=engine,
        prompt_registry=registry,
        session_id="session-test",
        dry_run_default=True,
    )
    return cli, engine, output_adapter, registry
