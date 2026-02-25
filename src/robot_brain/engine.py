"""Main orchestration engine for one-turn task loop."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Any

from robot_brain.audit import DecisionRecord
from robot_brain.clarification import should_request_clarification
from robot_brain.interfaces import AuditSink
from robot_brain.interfaces import CommandExecutor
from robot_brain.interfaces import MemoryStore
from robot_brain.emergency_stop import EmergencyStopLatch
from robot_brain.execution_guard import ExecutionGuard
from robot_brain.models import IntentType
from robot_brain.models import model_to_dict
from robot_brain.models import PromptRef
from robot_brain.models import ToolCallRecord
from robot_brain.models import TurnContext
from robot_brain.planning import ExecutionPlan
from robot_brain.planning import build_execution_plan
from robot_brain.robot_profile import RobotProfile
from robot_brain.robot_profile import get_robot_profile
from robot_brain.safety_policy import SafetyPolicy
from robot_brain.safety_policy import enforce_safety_policy
from robot_brain.services.classifier import IntentClassifierService
from robot_brain.services.command_generation import CommandGenerationService
from robot_brain.services.smalltalk import SmalltalkService
from robot_brain.structured_logging import log_event

_MIN_ACTION_CONFIDENCE = 0.6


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
        emergency_latch: EmergencyStopLatch | None = None,
        execution_guard: ExecutionGuard | None = None,
        robot_profile: RobotProfile | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self.classifier = classifier
        self.command_generator = command_generator
        self.smalltalk = smalltalk
        self.executor = executor
        self.memory = memory
        self.audit_sinks = audit_sinks
        self.emergency_latch = emergency_latch or EmergencyStopLatch()
        self.execution_guard = execution_guard or ExecutionGuard()
        self.robot_profile = robot_profile or get_robot_profile("default")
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
        _append_prompt_ref(decision, self.classifier.last_base_prompt)
        decision.model = classifier_response.model
        decision.classification_result = classification.intent.value
        decision.classification_confidence = classification.confidence
        decision.reasoning_summary = classification.reasoning_summary
        decision.tool_calls.append(
            model_to_dict(
                ToolCallRecord(
                    tool_type="llm",
                    name="intent_classifier",
                    status="OK",
                    summary=f"intent={classification.intent.value}",
                    details={"confidence": classification.confidence},
                )
            )
        )
        self._log(
            event="intent_classified",
            turn=turn,
            message="Intent classified.",
            details={
                "intent": classification.intent.value,
                "confidence": classification.confidence,
                "reasoning_summary": classification.reasoning_summary,
            },
        )

        if should_request_clarification(classification.intent, turn.user_input):
            assistant_message = (
                "Your request seems ambiguous. Please provide a clear action sequence, "
                "for example: move forward 30cm, then turn right 45."
            )
            decision.final_decision = "REQUEST_CLARIFICATION_AMBIGUOUS"
            usage = classifier_response.usage
            command_payload = None
            execution_outcome = None
            self._log(
                event="ambiguous_clarification_requested",
                turn=turn,
                message="Ambiguous request requires clarification.",
                details={"intent": classification.intent.value},
            )
        elif (
            classification.intent in {IntentType.ROBOT_ACTION, IntentType.MIXED}
            and classification.confidence < _MIN_ACTION_CONFIDENCE
        ):
            assistant_message = (
                "I am not confident enough to execute that safely. "
                "Please clarify the action in explicit command terms."
            )
            decision.final_decision = "REQUEST_CLARIFICATION_LOW_CONFIDENCE"
            usage = classifier_response.usage
            command_payload = None
            execution_outcome = None
            self._log(
                event="low_confidence_clarification_requested",
                turn=turn,
                message="Low-confidence action classification requested clarification.",
                details={
                    "confidence": classification.confidence,
                    "threshold": _MIN_ACTION_CONFIDENCE,
                },
            )
        elif classification.intent in {IntentType.ROBOT_ACTION, IntentType.MIXED}:
            generation_context = _build_action_generation_context(
                user_input=turn.user_input,
                full_context=context,
            )
            generation = self.command_generator.generate(turn.user_input, generation_context)
            decision.tool_calls.append(
                model_to_dict(
                    ToolCallRecord(
                        tool_type="llm",
                        name="command_generation",
                        status="OK",
                        summary="Generated candidate command payload.",
                        details={
                            "retries_used": generation.retries_used,
                            "attempts": generation.attempts,
                        },
                    )
                )
            )
            decision.prompts.append(
                PromptRef(
                    prompt_id=generation.prompt.prompt_id,
                    version=generation.prompt.version,
                    sha256=generation.prompt.sha256,
                )
            )
            _append_prompt_ref(decision, generation.base_prompt)
            decision.produced_json = generation.payload
            decision.validation_outcome = model_to_dict(generation.validation)
            decision.tool_calls.append(
                model_to_dict(
                    ToolCallRecord(
                        tool_type="validator",
                        name="command_schema_v1",
                        status="VALID" if generation.validation.is_valid else "INVALID",
                        summary="Validated generated command payload.",
                        details={"errors": generation.validation.errors},
                    )
                )
            )
            self._log(
                event="command_validation_result",
                turn=turn,
                message="Command JSON validation completed.",
                details={
                    "is_valid": generation.validation.is_valid,
                    "errors": generation.validation.errors,
                },
            )

            if generation.validation.is_valid and generation.payload is not None:
                commands = generation.payload["commands"]
                plan = build_execution_plan(generation.payload)
                decision.execution_plan = model_to_dict(plan)
                if self.emergency_latch.engaged:
                    assistant_message = (
                        "Emergency stop is engaged. I executed nothing. Use /estop-release to enable actions."
                    )
                    decision.final_decision = "REFUSE_EMERGENCY_STOP"
                    execution_outcome = None
                    self._log(
                        event="emergency_stop_blocked",
                        turn=turn,
                        message="Execution blocked by emergency stop latch.",
                        details={"command_count": len(commands)},
                    )
                    usage = generation.response.usage
                    command_payload = generation.payload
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
                safety = enforce_safety_policy(
                    commands, policy=_safety_policy_from_profile(self.robot_profile)
                )
                decision.safety_outcome = model_to_dict(safety)
                decision.tool_calls.append(
                    model_to_dict(
                        ToolCallRecord(
                            tool_type="policy",
                            name="safety_policy",
                            status="ALLOW" if safety.is_safe else "DENY",
                            summary="Applied safety policy to validated commands.",
                            details={"errors": safety.errors},
                        )
                    )
                )
                self._log(
                    event="safety_policy_evaluated",
                    turn=turn,
                    message="Safety policy evaluated.",
                    details={"is_safe": safety.is_safe, "errors": safety.errors},
                )
                if not safety.is_safe:
                    assistant_message = (
                        "I parsed valid commands, but they violate safety policy limits, so I executed nothing."
                    )
                    decision.final_decision = "REFUSE_SAFETY_POLICY"
                    execution_outcome = None
                    self._log(
                        event="safety_policy_refused",
                        turn=turn,
                        message="Validated commands refused by safety policy.",
                        details={"errors": safety.errors},
                    )
                    usage = generation.response.usage
                    command_payload = generation.payload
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
                guard = self.execution_guard.evaluate(commands)
                decision.execution_guard = model_to_dict(guard)
                decision.tool_calls.append(
                    model_to_dict(
                        ToolCallRecord(
                            tool_type="policy",
                            name="execution_guard",
                            status="ALLOW" if guard.is_allowed else "DENY",
                            summary="Applied cooldown/dedup execution guard.",
                            details={"kind": guard.kind, "reason": guard.reason},
                        )
                    )
                )
                self._log(
                    event="execution_guard_evaluated",
                    turn=turn,
                    message="Execution guard evaluated.",
                    details={
                        "is_allowed": guard.is_allowed,
                        "kind": guard.kind,
                        "reason": guard.reason,
                    },
                )
                if not guard.is_allowed:
                    assistant_message = (
                        "I blocked command execution due to safety timing guards. "
                        f"Reason: {guard.reason}"
                    )
                    decision.final_decision = "REFUSE_EXECUTION_GUARD"
                    execution_outcome = None
                    self._log(
                        event="execution_guard_refused",
                        turn=turn,
                        message="Execution refused by guard.",
                        details={"kind": guard.kind, "reason": guard.reason},
                    )
                    usage = generation.response.usage
                    command_payload = generation.payload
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
                self._log(
                    event="parsed_command_list",
                    turn=turn,
                    message="Parsed validated command list.",
                    details={"commands": commands, "command_count": len(commands)},
                )
                execution = _execute_plan(self.executor, plan, dry_run=dry_run)
                self.execution_guard.mark_executed(commands)
                decision.execution_outcome = model_to_dict(execution)
                decision.tool_calls.append(
                    model_to_dict(
                        ToolCallRecord(
                            tool_type="executor",
                            name=self.executor.__class__.__name__,
                            status="EXECUTED",
                            summary="Executed plan through command executor.",
                            details={"step_count": len(execution.steps), "dry_run": dry_run},
                        )
                    )
                )
                decision.hardware_target = _build_hardware_target(
                    self.executor,
                    dry_run=dry_run,
                    robot_profile_id=self.robot_profile.profile_id,
                )
                decision.mapped_action_summary = _build_mapped_action_summary(execution.steps)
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
                self._log(
                    event="execution_summary",
                    turn=turn,
                    message="Execution summary captured.",
                    details={
                        "hardware_target": decision.hardware_target,
                        "mapped_action_summary": decision.mapped_action_summary,
                        "step_count": len(execution.steps),
                    },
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
                    details={
                        "errors": generation.validation.errors,
                        "attempts": generation.attempts,
                    },
                )

            usage = generation.response.usage
            command_payload = generation.payload
        elif classification.intent == IntentType.SMALLTALK:
            talk = self.smalltalk.respond(turn.user_input, context)
            decision.tool_calls.append(
                model_to_dict(
                    ToolCallRecord(
                        tool_type="llm",
                        name="smalltalk_generation",
                        status="OK",
                        summary="Generated smalltalk response.",
                        details={},
                    )
                )
            )
            decision.prompts.append(
                PromptRef(
                    prompt_id=talk.prompt.prompt_id,
                    version=talk.prompt.version,
                    sha256=talk.prompt.sha256,
                )
            )
            _append_prompt_ref(decision, talk.base_prompt)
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
        else:
            assistant_message = (
                "I can chat and execute only safe robot commands (MOVE, TURN, STOP, SAY, WAIT). "
                "I did not execute any action."
            )
            decision.final_decision = "REFUSE_UNSUPPORTED_REQUEST"
            usage = classifier_response.usage
            command_payload = None
            execution_outcome = None
            self._log(
                event="unsupported_intent_refused",
                turn=turn,
                message="Unsupported request refused without execution.",
                details={"classification_result": classification.intent.value},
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


def _build_hardware_target(
    executor: CommandExecutor, *, dry_run: bool, robot_profile_id: str
) -> dict[str, Any]:
    return {
        "executor": executor.__class__.__name__,
        "pin_profile": getattr(executor, "pin_profile", None),
        "robot_profile": robot_profile_id,
        "dry_run": dry_run,
    }


def _build_mapped_action_summary(steps: list[Any]) -> list[str]:
    summary: list[str] = []
    for step in steps:
        command = getattr(step, "command", {})
        if isinstance(command, dict):
            op = command.get("op")
            cmd = command.get("cmd")
            value = op or cmd
            if isinstance(value, str):
                summary.append(value)
    return summary


def _execute_plan(
    executor: CommandExecutor, plan: ExecutionPlan, *, dry_run: bool
):
    execute_plan = getattr(executor, "execute_plan", None)
    if callable(execute_plan):
        return execute_plan(plan, dry_run=dry_run)
    return executor.execute(plan.commands, dry_run=dry_run)


def _safety_policy_from_profile(profile: RobotProfile) -> SafetyPolicy:
    return SafetyPolicy(
        max_commands_per_turn=profile.max_commands_per_turn,
        max_distance_cm=profile.max_distance_cm,
        max_angle_deg=profile.max_angle_deg,
        max_wait_ms=profile.max_wait_ms,
        max_speed=profile.max_speed,
    )


def _append_prompt_ref(decision: DecisionRecord, prompt_template) -> None:
    if prompt_template is None:
        return
    candidate = PromptRef(
        prompt_id=prompt_template.prompt_id,
        version=prompt_template.version,
        sha256=prompt_template.sha256,
    )
    for existing in decision.prompts:
        if (
            existing.prompt_id == candidate.prompt_id
            and existing.version == candidate.version
            and existing.sha256 == candidate.sha256
        ):
            return
    decision.prompts.append(candidate)


def _build_action_generation_context(
    *, user_input: str, full_context: list[dict[str, str]]
) -> list[dict[str, str]]:
    if _explicit_replay_request(user_input):
        return full_context
    return []


def _explicit_replay_request(user_input: str) -> bool:
    lower = user_input.lower()
    replay_markers = (
        "repeat",
        "again",
        "as before",
        "same as before",
        "previous command",
        "previous commands",
        "last command",
        "last commands",
        "continue previous",
        "continue with previous",
    )
    return any(marker in lower for marker in replay_markers)
