import json

from robot_brain.command_schema import parse_and_validate_command_list
from robot_brain.command_schema import validate_command_list_payload


def test_validate_accepts_valid_command_list() -> None:
    payload = {
        "type": "COMMAND_LIST",
        "commands": [
            {
                "cmd": "MOVE",
                "direction": "forward",
                "distance_cm": 30,
                "speed": 0.4,
            },
            {"cmd": "TURN", "direction": "left", "angle_deg": 45, "speed": 0.3},
            {"cmd": "SAY", "text": "Moving now."},
            {"cmd": "WAIT", "duration_ms": 250},
            {"cmd": "STOP"},
        ],
        "assistant_message": "Executing sequence.",
    }
    outcome = validate_command_list_payload(payload)
    assert outcome.is_valid is True
    assert outcome.errors == []


def test_validate_rejects_unknown_top_level_key() -> None:
    payload = {
        "type": "COMMAND_LIST",
        "commands": [{"cmd": "STOP"}],
        "assistant_message": "Stopping.",
        "unexpected": True,
    }
    outcome = validate_command_list_payload(payload)
    assert outcome.is_valid is False
    assert any("Unknown top-level keys" in err for err in outcome.errors)


def test_validate_rejects_extra_command_field() -> None:
    payload = {
        "type": "COMMAND_LIST",
        "commands": [{"cmd": "STOP", "speed": 0.1}],
        "assistant_message": "Stopping.",
    }
    outcome = validate_command_list_payload(payload)
    assert outcome.is_valid is False
    assert any("unknown fields" in err for err in outcome.errors)


def test_validate_rejects_invalid_speed_range() -> None:
    payload = {
        "type": "COMMAND_LIST",
        "commands": [
            {"cmd": "MOVE", "direction": "forward", "distance_cm": 20, "speed": 1.2}
        ],
        "assistant_message": "Moving.",
    }
    outcome = validate_command_list_payload(payload)
    assert outcome.is_valid is False
    assert any("speed must be a number in range [0, 1]" in err for err in outcome.errors)


def test_parse_and_validate_rejects_invalid_json() -> None:
    payload, outcome = parse_and_validate_command_list('{"type":')
    assert payload is None
    assert outcome.is_valid is False
    assert any("Invalid JSON" in err for err in outcome.errors)


def test_parse_and_validate_round_trip_valid_json() -> None:
    raw = json.dumps(
        {
            "type": "COMMAND_LIST",
            "commands": [{"cmd": "STOP"}],
            "assistant_message": "OK.",
        }
    )
    payload, outcome = parse_and_validate_command_list(raw)
    assert payload is not None
    assert outcome.is_valid is True
    assert payload["schema_version"] == "1.0"


def test_validate_accepts_supported_schema_version() -> None:
    payload = {
        "schema_version": "1.0",
        "type": "COMMAND_LIST",
        "commands": [{"cmd": "STOP"}],
        "assistant_message": "ok",
    }
    outcome = validate_command_list_payload(payload)
    assert outcome.is_valid is True


def test_validate_rejects_unsupported_schema_version() -> None:
    payload = {
        "schema_version": "2.0",
        "type": "COMMAND_LIST",
        "commands": [{"cmd": "STOP"}],
        "assistant_message": "ok",
    }
    outcome = validate_command_list_payload(payload)
    assert outcome.is_valid is False
    assert any("schema_version" in error for error in outcome.errors)
