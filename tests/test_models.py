from robot_brain.models import ClassificationResult
from robot_brain.models import ExecutionOutcome
from robot_brain.models import ExecutionStepResult
from robot_brain.models import IntentType
from robot_brain.models import TurnContext
from robot_brain.models import model_to_dict


def test_intent_enum_values_are_stable() -> None:
    assert IntentType.SMALLTALK.value == "SMALLTALK"
    assert IntentType.ROBOT_ACTION.value == "ROBOT_ACTION"
    assert IntentType.MIXED.value == "MIXED"
    assert IntentType.UNSUPPORTED.value == "UNSUPPORTED"


def test_turn_context_defaults_timestamp() -> None:
    turn = TurnContext(session_id="s1", turn_id="t1", user_input="hello")
    assert turn.timestamp_utc
    assert turn.session_id == "s1"
    assert turn.turn_id == "t1"


def test_model_to_dict_handles_nested_dataclasses() -> None:
    outcome = ExecutionOutcome(
        executed=True,
        dry_run=True,
        steps=[
            ExecutionStepResult(
                command={"cmd": "SAY", "text": "Hi"},
                status="DRY_RUN",
                detail="Printed only.",
            )
        ],
    )
    payload = model_to_dict(outcome)
    assert payload["executed"] is True
    assert payload["steps"][0]["command"]["cmd"] == "SAY"


def test_classification_result_contains_summary_not_cot() -> None:
    result = ClassificationResult(
        intent=IntentType.SMALLTALK, reasoning_summary="Greeting request."
    )
    assert result.reasoning_summary == "Greeting request."
