from robot_brain.clarification import should_request_clarification
from robot_brain.models import IntentType


def test_clarification_detects_ambiguous_mixed_marker() -> None:
    assert (
        should_request_clarification(
            IntentType.MIXED, "hey robot, maybe move forward 20cm or tell me a joke"
        )
        is True
    )


def test_clarification_allows_clear_action_or_smalltalk() -> None:
    assert should_request_clarification(IntentType.ROBOT_ACTION, "move forward 20cm") is False
    assert should_request_clarification(IntentType.SMALLTALK, "tell me a joke") is False
