"""CLI entrypoint for Robot Brain."""

from __future__ import annotations

from uuid import uuid4

from robot_brain.adapters.text import TextInputAdapter
from robot_brain.adapters.text import TextOutputAdapter
from robot_brain.app import build_engine_and_registry
from robot_brain.config import load_runtime_config
from robot_brain.engine import RobotBrainEngine
from robot_brain.engine import TurnResult
from robot_brain.interfaces import InputAdapter
from robot_brain.interfaces import OutputAdapter
from robot_brain.prompt_registry import PromptRegistry


class RobotBrainCLI:
    def __init__(
        self,
        *,
        input_adapter: InputAdapter,
        output_adapter: OutputAdapter,
        engine: RobotBrainEngine,
        prompt_registry: PromptRegistry,
        session_id: str,
        dry_run_default: bool,
    ) -> None:
        self.input_adapter = input_adapter
        self.output_adapter = output_adapter
        self.engine = engine
        self.prompt_registry = prompt_registry
        self.session_id = session_id
        self.dry_run_default = dry_run_default
        self._turn_counter = 0

    def run(self) -> None:
        self.output_adapter.write(
            "Robot Brain ready. Commands: /help, /reload-prompts, /quit"
        )
        running = True
        while running:
            user_input = self.input_adapter.read()
            running = self.handle_input(user_input)

    def handle_input(self, user_input: str) -> bool:
        if not user_input:
            return True

        if user_input == "/help":
            self.output_adapter.write(
                "Available commands: /help, /reload-prompts, /quit. "
                "Any other text is sent to the robot brain."
            )
            return True

        if user_input == "/reload-prompts":
            try:
                self.prompt_registry.reload()
            except Exception as exc:  # noqa: BLE001
                self.output_adapter.write(f"Prompt reload failed: {exc}")
            else:
                self.output_adapter.write("Prompts reloaded.")
            return True

        if user_input in {"/quit", "/exit"}:
            self.output_adapter.write("Bye.")
            return False

        self._turn_counter += 1
        turn_id = f"turn-{self._turn_counter:04d}"
        result = self.engine.handle_turn(
            turn=_make_turn(self.session_id, turn_id, user_input),
            dry_run=self.dry_run_default,
        )
        self._print_result(result)
        return True

    def _print_result(self, result: TurnResult) -> None:
        self.output_adapter.write(result.assistant_message)
        if result.command_payload is not None:
            commands = result.command_payload.get("commands", [])
            self.output_adapter.write(f"Actions: {commands}")


def _make_turn(session_id: str, turn_id: str, user_input: str):
    from robot_brain.models import TurnContext

    return TurnContext(session_id=session_id, turn_id=turn_id, user_input=user_input)


def main() -> None:
    config = load_runtime_config()
    engine, prompt_registry = build_engine_and_registry(config)
    cli = RobotBrainCLI(
        input_adapter=TextInputAdapter(),
        output_adapter=TextOutputAdapter(),
        engine=engine,
        prompt_registry=prompt_registry,
        session_id=f"session-{uuid4().hex[:8]}",
        dry_run_default=config.dry_run_default,
    )
    cli.run()
