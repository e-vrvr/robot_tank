import json

from robot_brain.providers.local_rule_based import LocalRuleBasedProvider


def test_local_provider_classifies_action() -> None:
    provider = LocalRuleBasedProvider()
    result = provider.complete(
        prompt="INTENT_CLASSIFICATION", user_input="move forward 30cm", context=[], temperature=0.0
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
