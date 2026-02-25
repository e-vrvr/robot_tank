"""CLI entrypoint for Robot Brain."""

from __future__ import annotations

import json
from uuid import uuid4

from robot_brain.adapters.text import TextInputAdapter
from robot_brain.adapters.text import TextOutputAdapter
from robot_brain.app import build_engine_and_registry
from robot_brain.config import load_runtime_config
from robot_brain.engine import RobotBrainEngine
from robot_brain.engine import TurnResult
from robot_brain.interfaces import InputAdapter
from robot_brain.interfaces import OutputAdapter
from robot_brain.provider_health import provider_health_snapshot
from robot_brain.prompt_registry import PromptRegistry
from robot_brain.replay import DecisionReplayService
from robot_brain.robot_identity import RobotIdentityStore
from robot_brain.structured_logging import log_event
from robot_brain.wake_phrase import parse_wake_phrase


class RobotBrainCLI:
    def __init__(
        self,
        *,
        input_adapter: InputAdapter,
        output_adapter: OutputAdapter,
        engine: RobotBrainEngine,
        prompt_registry: PromptRegistry,
        robot_identity_store: RobotIdentityStore,
        replay_service: DecisionReplayService | None = None,
        session_id: str,
        dry_run_default: bool,
        logger=None,
    ) -> None:
        self.input_adapter = input_adapter
        self.output_adapter = output_adapter
        self.engine = engine
        self.prompt_registry = prompt_registry
        self.robot_identity_store = robot_identity_store
        self.replay_service = replay_service
        self.session_id = session_id
        self.dry_run_default = dry_run_default
        self.logger = logger
        self._turn_counter = 0
        self._meta_counter = 0
        self._trace_enabled = False
        self._last_trace: dict[str, object] | None = None

    def run(self) -> None:
        self.output_adapter.write(
            "Robot Brain ready. Commands: /help, /reload-prompts, /hardware-status, "
            "/robot-name, /set-robot-name <name>, /estop, /estop-release, "
            "/replay <turn_id>, /trace on|off, /trace-last, /quit"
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
                "Available commands: /help, /reload-prompts, /hardware-status, "
                "/robot-name, /set-robot-name <name>, /estop, /estop-release, "
                "/replay <turn_id>, /trace on|off, /trace-last, /quit. "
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

        if user_input == "/hardware-status":
            self.output_adapter.write(self._hardware_status_message())
            return True

        if user_input == "/robot-name":
            name = self.robot_identity_store.get_name()
            self.output_adapter.write(f"Robot name: {name}")
            return True

        if user_input.startswith("/set-robot-name"):
            _, _, maybe_name = user_input.partition(" ")
            name = maybe_name.strip()
            if not name:
                self.output_adapter.write("Usage: /set-robot-name <name>")
                return True
            self.robot_identity_store.set_name(name)
            self.output_adapter.write(f"Robot name updated to: {name}")
            self._meta_counter += 1
            self._log_meta_event(
                event="robot_name_updated",
                message="Robot name updated via CLI command.",
                details={"robot_name": name},
                meta_index=self._meta_counter,
            )
            return True

        if user_input == "/estop":
            self.engine.emergency_latch.engage()
            self.output_adapter.write("Emergency stop engaged. Action execution is now blocked.")
            self._meta_counter += 1
            self._log_meta_event(
                event="emergency_stop_engaged",
                message="Emergency stop engaged via CLI command.",
                details={},
                meta_index=self._meta_counter,
            )
            return True

        if user_input == "/estop-release":
            self.engine.emergency_latch.release()
            self.output_adapter.write("Emergency stop released. Action execution is enabled.")
            self._meta_counter += 1
            self._log_meta_event(
                event="emergency_stop_released",
                message="Emergency stop released via CLI command.",
                details={},
                meta_index=self._meta_counter,
            )
            return True

        if user_input.startswith("/replay"):
            _, _, turn_id_raw = user_input.partition(" ")
            turn_id = turn_id_raw.strip()
            if not turn_id:
                self.output_adapter.write("Usage: /replay <turn_id>")
                return True
            if self.replay_service is None:
                self.output_adapter.write("Replay service is not configured.")
                return True
            replay_result = self.replay_service.replay_turn(turn_id)
            self.output_adapter.write(replay_result.message)
            if replay_result.execution_outcome is not None:
                self.output_adapter.write(
                    f"Replay execution outcome: {replay_result.execution_outcome}"
                )
            return True

        if user_input.startswith("/trace"):
            _, _, mode = user_input.partition(" ")
            mode = mode.strip().lower()
            if mode == "on":
                self._trace_enabled = True
                self.output_adapter.write("Trace enabled.")
                return True
            if mode == "off":
                self._trace_enabled = False
                self.output_adapter.write("Trace disabled.")
                return True
            self.output_adapter.write("Usage: /trace on|off")
            return True

        if user_input == "/trace-last":
            if self._last_trace is None:
                self.output_adapter.write("No trace captured yet.")
                return True
            self.output_adapter.write(json.dumps(self._last_trace, ensure_ascii=True))
            return True

        if user_input in {"/quit", "/exit"}:
            self.output_adapter.write("Bye.")
            return False

        robot_name = self.robot_identity_store.get_name()
        pending_turn = self._turn_counter + 1
        pending_turn_id = f"turn-{pending_turn:04d}"
        self._log_cli_event(
            event="incoming_input_received",
            turn_id=pending_turn_id,
            message="Raw input received.",
            details={"raw_input": user_input},
        )
        wake_result = parse_wake_phrase(user_input, robot_name)
        normalized_input = wake_result.normalized_text
        self._log_cli_event(
            event="wake_phrase_processed",
            turn_id=pending_turn_id,
            message="Wake phrase parsing completed.",
            details={
                "robot_name": robot_name,
                "addressed": wake_result.addressed,
                "normalized_input": normalized_input,
            },
        )
        if wake_result.addressed and not normalized_input:
            self.output_adapter.write(f"Yes, {robot_name}?")
            return True

        self._turn_counter += 1
        turn_id = f"turn-{self._turn_counter:04d}"
        result = self.engine.handle_turn(
            turn=_make_turn(self.session_id, turn_id, normalized_input),
            dry_run=self.dry_run_default,
        )
        self._last_trace = {
            "turn_id": turn_id,
            "raw_input": user_input,
            "normalized_input": normalized_input,
            "intent": result.intent.value,
            "assistant_message": result.assistant_message,
            "command_payload": result.command_payload,
            "execution_outcome": result.execution_outcome,
        }
        if self._trace_enabled:
            self.output_adapter.write(
                f"[trace] {json.dumps(self._last_trace, ensure_ascii=True)}"
            )
        self._print_result(result)
        return True

    def _print_result(self, result: TurnResult) -> None:
        self.output_adapter.write(result.assistant_message)
        if result.command_payload is not None:
            commands = result.command_payload.get("commands", [])
            self.output_adapter.write(f"Actions: {commands}")

    def _hardware_status_message(self) -> str:
        executor = self.engine.executor
        executor_name = executor.__class__.__name__
        pin_profile = getattr(executor, "pin_profile", "n/a")
        provider = self.engine.classifier.provider
        provider_snapshot = provider_health_snapshot(provider)
        provider_name = str(provider_snapshot.get("provider", "unknown"))
        provider_healthy = str(bool(provider_snapshot.get("healthy", False))).lower()
        provider_members = provider_snapshot.get("members", [])
        member_summary = ""
        if isinstance(provider_members, list) and provider_members:
            joined = ",".join(
                f"{item.get('name')}:{'up' if item.get('healthy') else 'down'}"
                for item in provider_members
            )
            member_summary = f", provider_chain={joined}"
        return (
            "Hardware status: "
            f"executor={executor_name}, "
            f"profile={pin_profile}, "
            f"robot_profile={self.engine.robot_profile.profile_id}, "
            f"provider={provider_name}, "
            f"provider_healthy={provider_healthy}"
            f"{member_summary}, "
            f"estop={str(self.engine.emergency_latch.engaged).lower()}, "
            f"dry_run_default={str(self.dry_run_default).lower()}"
        )

    def _log_meta_event(
        self, *, event: str, message: str, details: dict[str, str], meta_index: int
    ) -> None:
        if self.logger is None:
            return
        log_event(
            self.logger,
            event=event,
            session_id=self.session_id,
            turn_id=f"meta-{meta_index:04d}",
            message=message,
            details=details,
        )

    def _log_cli_event(
        self, *, event: str, turn_id: str, message: str, details: dict[str, object]
    ) -> None:
        if self.logger is None:
            return
        log_event(
            self.logger,
            event=event,
            session_id=self.session_id,
            turn_id=turn_id,
            message=message,
            details=details,
        )


def _make_turn(session_id: str, turn_id: str, user_input: str):
    from robot_brain.models import TurnContext

    return TurnContext(session_id=session_id, turn_id=turn_id, user_input=user_input)


def main() -> None:
    config = load_runtime_config()
    engine, prompt_registry = build_engine_and_registry(config)
    replay_service = DecisionReplayService(
        audit_jsonl_path=config.audit_jsonl_path,
        executor=engine.executor,
    )
    cli = RobotBrainCLI(
        input_adapter=TextInputAdapter(),
        output_adapter=TextOutputAdapter(),
        engine=engine,
        prompt_registry=prompt_registry,
        robot_identity_store=RobotIdentityStore(),
        replay_service=replay_service,
        session_id=f"session-{uuid4().hex[:8]}",
        dry_run_default=config.dry_run_default,
        logger=engine.logger,
    )
    cli.run()


if __name__ == "__main__":
    main()
