from robot_brain.command_normalization import normalize_generated_payload


def test_normalize_forward_alias_to_move_forward_defaults() -> None:
    payload = {
        "type": "COMMAND_LIST",
        "commands": [{"cmd": "FORWARD"}],
        "assistant_message": "ok",
    }
    normalized = normalize_generated_payload(payload, user_input="move forward")
    command = normalized["commands"][0]
    assert command["cmd"] == "MOVE"
    assert command["direction"] == "forward"
    assert command["distance_cm"] == 30
    assert command["speed"] == 0.4


def test_normalize_run_go_and_ahead_aliases_to_move_forward() -> None:
    for alias in ("RUN", "GO", "AHEAD"):
        payload = {
            "type": "COMMAND_LIST",
            "commands": [{"cmd": alias}],
            "assistant_message": "ok",
        }
        normalized = normalize_generated_payload(payload, user_input="run")
        command = normalized["commands"][0]
        assert command["cmd"] == "MOVE"
        assert command["direction"] == "forward"


def test_normalize_command_type_key_alias_to_cmd() -> None:
    payload = {
        "type": "COMMAND_LIST",
        "commands": [
            {
                "type": "MOVE",
                "direction": "forward",
                "distance_cm": 30,
                "speed": 0.4,
            },
            {
                "type": "TURN",
                "direction": "left",
                "angle_deg": 90,
                "speed": 0.3,
            },
        ],
        "assistant_message": "Moving.",
    }
    normalized = normalize_generated_payload(payload, user_input="move forward then turn left")
    assert normalized["commands"][0]["cmd"] == "MOVE"
    assert normalized["commands"][1]["cmd"] == "TURN"
