from copy import deepcopy

from robot_brain.executors.mock import MockExecutor
from robot_brain.planning import build_execution_plan


def test_build_execution_plan_uses_payload_fields() -> None:
    payload = {
        "schema_version": "1.0",
        "type": "COMMAND_LIST",
        "commands": [{"cmd": "STOP"}],
        "assistant_message": "ok",
    }
    plan = build_execution_plan(payload)
    assert plan.capability_id == "COMMAND_LIST"
    assert plan.schema_version == "1.0"
    assert plan.assistant_message == "ok"
    assert plan.commands[0]["cmd"] == "STOP"


def test_build_execution_plan_defaults_schema_version() -> None:
    payload = {
        "type": "COMMAND_LIST",
        "commands": [{"cmd": "STOP"}],
        "assistant_message": "ok",
    }
    plan = build_execution_plan(payload)
    assert plan.schema_version == "1.0"


def test_mock_executor_execute_plan_does_not_mutate_payload() -> None:
    payload = {
        "schema_version": "1.0",
        "type": "COMMAND_LIST",
        "commands": [{"cmd": "STOP"}],
        "assistant_message": "ok",
    }
    before = deepcopy(payload)
    plan = build_execution_plan(payload)
    executor = MockExecutor()
    outcome = executor.execute_plan(plan, dry_run=True)
    assert outcome.steps[0].command["cmd"] == "STOP"
    assert payload == before
