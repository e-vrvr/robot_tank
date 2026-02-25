import json

from robot_brain.providers.local_rule_based import LocalRuleBasedProvider
import pytest


def test_local_provider_classifies_action() -> None:
    provider = LocalRuleBasedProvider()
    result = provider.complete(
        prompt="INTENT_CLASSIFICATION", user_input="move forward 30cm", context=[], temperature=0.0
    )
    payload = json.loads(result.text)
    assert payload["intent"] == "ROBOT_ACTION"


def test_local_provider_classifies_go_back_as_action() -> None:
    provider = LocalRuleBasedProvider()
    result = provider.complete(
        prompt="INTENT_CLASSIFICATION", user_input="now go back", context=[], temperature=0.0
    )
    payload = json.loads(result.text)
    assert payload["intent"] == "ROBOT_ACTION"


def test_local_provider_generates_command_list() -> None:
    provider = LocalRuleBasedProvider()
    result = provider.complete(
        prompt="COMMAND_GENERATION", user_input="turn left 45", context=[], temperature=0.0
    )
    payload = json.loads(result.text)
    assert payload["type"] == "COMMAND_LIST"
    assert payload["commands"][0]["cmd"] == "TURN"


def test_local_provider_generates_move_forward_with_default_distance() -> None:
    provider = LocalRuleBasedProvider()
    result = provider.complete(
        prompt="COMMAND_GENERATION", user_input="MOVE FORWARD", context=[], temperature=0.0
    )
    payload = json.loads(result.text)
    assert payload["commands"][0] == {
        "cmd": "MOVE",
        "direction": "forward",
        "distance_cm": 30,
        "speed": 0.4,
    }


@pytest.mark.parametrize("phrase", ["move ahead", "go forward", "run"])
def test_local_provider_maps_forward_aliases_to_move(phrase: str) -> None:
    provider = LocalRuleBasedProvider()
    result = provider.complete(
        prompt="COMMAND_GENERATION", user_input=phrase, context=[], temperature=0.0
    )
    payload = json.loads(result.text)
    assert payload["commands"][0]["cmd"] == "MOVE"
    assert payload["commands"][0]["direction"] == "forward"
    assert payload["commands"][0]["distance_cm"] == 30


def test_local_provider_maps_go_back_to_move_backward() -> None:
    provider = LocalRuleBasedProvider()
    result = provider.complete(
        prompt="COMMAND_GENERATION", user_input="now go back", context=[], temperature=0.0
    )
    payload = json.loads(result.text)
    assert payload["commands"][0]["cmd"] == "MOVE"
    assert payload["commands"][0]["direction"] == "backward"
