"""Main orchestration engine for one-turn task loop."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Any

from robot_brain.audit import DecisionRecord
from robot_brain.interfaces import AuditSink
from robot_brain.interfaces import CommandExecutor
from robot_brain.interfaces import MemoryStore
from robot_brain.models import IntentType
from robot_brain.models import model_to_dict
from robot_brain.models import PromptRef
from robot_brain.models import TurnContext
from robot_brain.services.classifier import IntentClassifierService
from robot_brain.services.command_generation import CommandGenerationService
from robot_brain.services.smalltalk import SmalltalkService
from robot_brain.structured_logging import log_event


@dataclass(slots=True)
class TurnResult:
    assistant_message: str
    intent: IntentType
    command_payload: dict[str, Any] | None
    execution_outcome: dict[str, Any] | None


class RobotBrainEngine:
    def __init__(
        self,
        *,
        classifier: IntentClassifierService,
        command_generator: CommandGenerationService,
        smalltalk: SmalltalkService,
        executor: CommandExecutor,
        memory: MemoryStore,
        audit_sinks: list[AuditSink],
        logger: logging.Logger | None = None,
    ) -> None:
        self.classifier = classifier
        self.command_generator = command_generator
        self.smalltalk = smalltalk
        self.executor = executor
        self.memory = memory
        self.audit_sinks = audit_sinks
        self.logger = logger

    def handle_turn(self, turn: TurnContext, *, dry_run: bool = True) -> TurnResult:
        self._log(
            event="turn_started",
            turn=turn,
            message="Handling turn.",
            details={"dry_run": dry_run},
        )
        self.memory.add_user_message(turn.user_input)
        context = self.memory.get_context_window()

        decision = DecisionRecord.create(
            session_id=turn.session_id, turn_id=turn.turn_id, user_input=turn.user_input
        )

        classification, classifier_response, classifier_prompt = self.classifier.classify(
            turn.user_input, context
        )
        decision.prompts.append(
            PromptRef(
                prompt_id=classifier_prompt.prompt_id,
                version=classifier_prompt.version,
                sha256=classifier_prompt.sha256,
            )
        )
        decision.model = classifier_response.model
        decision.classification_result = classification.intent.value
        decision.reasoning_summary = classification.reasoning_summary
        self._log(
            event="intent_classified",
            turn=turn,
            message="Intent classified.",
            details={
                "intent": classification.intent.value,
                "reasoning_summary": classification.reasoning_summary,
            },
        )

        if classification.intent in {IntentType.ROBOT_ACTION, IntentType.MIXED}:
            generation = self.command_generator.generate(turn.user_input, context)
            decision.prompts.append(
                PromptRef(
                    prompt_id=generation.prompt.prompt_id,
                    version=generation.prompt.version,
                    sha256=generation.prompt.sha256,
                )
            )
            decision.produced_json = generation.payload
            decision.validation_outcome = model_to_dict(generation.validation)

            if generation.validation.is_valid and generation.payload is not None:
                commands = generation.payload["commands"]
                execution = self.executor.execute(commands, dry_run=dry_run)
                decision.execution_outcome = model_to_dict(execution)
                decision.final_decision = "EXECUTE_COMMANDS"
                assistant_message = generation.payload.get(
                    "assistant_message", "Commands prepared."
                )
                execution_note = (
                    f" [execution: {len(commands)} command(s), dry_run={str(dry_run).lower()}]"
                )
                assistant_message = assistant_message + execution_note
                execution_outcome = decision.execution_outcome
                self._log(
                    event="commands_executed",
                    turn=turn,
                    message="Commands executed via executor.",
                    details={"command_count": len(commands), "dry_run": dry_run},
                )
            else:
                assistant_message = (
                    "I could not produce valid robot commands safely, so I executed nothing."
                )
                decision.final_decision = "REFUSE_INVALID_COMMANDS"
                execution_outcome = None
                self._log(
                    event="commands_refused",
                    turn=turn,
                    message="Command generation failed validation.",
                    details={"errors": generation.validation.errors},
                )

            usage = generation.response.usage
            command_payload = generation.payload
        else:
            talk = self.smalltalk.respond(turn.user_input, context)
            decision.prompts.append(
                PromptRef(
                    prompt_id=talk.prompt.prompt_id,
                    version=talk.prompt.version,
                    sha256=talk.prompt.sha256,
                )
            )
            decision.final_decision = "SMALLTALK_RESPONSE"
            assistant_message = talk.message
            usage = talk.response.usage
            command_payload = None
            execution_outcome = None
            self._log(
                event="smalltalk_response",
                turn=turn,
                message="Generated smalltalk response.",
                details={},
            )

        decision.assistant_message = assistant_message
        decision.temperature = 0.0
        decision.token_usage = {
            "prompt_tokens": usage.prompt_tokens,
            "completion_tokens": usage.completion_tokens,
            "total_tokens": usage.total_tokens,
        }

        self.memory.add_assistant_message(assistant_message)
        self._write_audit(decision)
        self._log(
            event="decision_record_written",
            turn=turn,
            message="Decision record persisted.",
            details={"final_decision": decision.final_decision},
        )

        return TurnResult(
            assistant_message=assistant_message,
            intent=classification.intent,
            command_payload=command_payload,
            execution_outcome=execution_outcome,
        )

    def _write_audit(self, decision: DecisionRecord) -> None:
        payload = decision.to_dict()
        for sink in self.audit_sinks:
            sink.write(payload)

    def _log(
        self, *, event: str, turn: TurnContext, message: str, details: dict[str, Any]
    ) -> None:
        if self.logger is None:
            return
        log_event(
            self.logger,
            event=event,
            session_id=turn.session_id,
            turn_id=turn.turn_id,
            message=message,
            details=details,
        )
