import pytest

from robot_brain.executors.freenove_mapping import map_commands_to_freenove_operations


def test_map_move_and_turn_commands() -> None:
    commands = [
        {"cmd": "MOVE", "direction": "forward", "distance_cm": 15, "speed": 0.5},
        {"cmd": "TURN", "direction": "right", "angle_deg": 90, "speed": 0.25},
    ]
    operations = map_commands_to_freenove_operations(
        commands, pwm_min=0.2, pwm_max=0.8
    )
    assert operations[0]["op"] == "MOTOR_DIRECTION"
    assert operations[0]["left"] == "forward"
    assert operations[3]["op"] == "MOVE_DISTANCE_CM"
    assert operations[4]["op"] == "MOTOR_DIRECTION"
    assert operations[4]["right"] == "backward"
    assert operations[7]["op"] == "TURN_ANGLE_DEG"
    assert operations[7]["angle_deg"] == 90


def test_map_stop_wait_say_commands() -> None:
    commands = [
        {"cmd": "STOP"},
        {"cmd": "WAIT", "duration_ms": 500},
        {"cmd": "SAY", "text": "Done."},
    ]
    operations = map_commands_to_freenove_operations(
        commands, pwm_min=0.2, pwm_max=0.8
    )
    assert operations[0]["op"] == "LEFT_MOTOR_PWM"
    assert operations[0]["value"] == 0.0
    assert operations[3]["op"] == "PAUSE_MS"
    assert operations[4]["op"] == "SAY_TEXT"
    assert operations[4]["text"] == "Done."


def test_map_rejects_unknown_command() -> None:
    with pytest.raises(ValueError, match="Unsupported command"):
        map_commands_to_freenove_operations(
            [{"cmd": "DANCE"}], pwm_min=0.2, pwm_max=0.8
        )


def test_map_rejects_invalid_speed() -> None:
    with pytest.raises(ValueError, match="speed must be in"):
        map_commands_to_freenove_operations(
            [{"cmd": "MOVE", "direction": "forward", "distance_cm": 10, "speed": 1.5}],
            pwm_min=0.2,
            pwm_max=0.8,
        )
