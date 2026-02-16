from robot_brain.safety_policy import SafetyPolicy
from robot_brain.safety_policy import enforce_safety_policy


def test_safety_policy_allows_safe_commands() -> None:
    outcome = enforce_safety_policy(
        [
            {"cmd": "MOVE", "direction": "forward", "distance_cm": 30, "speed": 0.4},
            {"cmd": "TURN", "direction": "left", "angle_deg": 45, "speed": 0.3},
            {"cmd": "WAIT", "duration_ms": 500},
            {"cmd": "STOP"},
        ]
    )
    assert outcome.is_safe is True
    assert outcome.errors == []


def test_safety_policy_denies_speed_distance_angle_and_wait_limits() -> None:
    policy = SafetyPolicy(
        max_speed=0.5,
        max_distance_cm=100,
        max_angle_deg=120,
        max_wait_ms=5_000,
    )
    outcome = enforce_safety_policy(
        [
            {"cmd": "MOVE", "direction": "forward", "distance_cm": 180, "speed": 0.7},
            {"cmd": "TURN", "direction": "right", "angle_deg": 180, "speed": 0.6},
            {"cmd": "WAIT", "duration_ms": 10_000},
        ],
        policy=policy,
    )
    assert outcome.is_safe is False
    assert any("max_distance_cm" in error for error in outcome.errors)
    assert any("max_angle_deg" in error for error in outcome.errors)
    assert any("max_wait_ms" in error for error in outcome.errors)
    assert any("max_speed" in error for error in outcome.errors)


def test_safety_policy_denies_too_many_commands() -> None:
    policy = SafetyPolicy(max_commands_per_turn=2)
    outcome = enforce_safety_policy(
        [{"cmd": "STOP"}, {"cmd": "WAIT", "duration_ms": 100}, {"cmd": "STOP"}],
        policy=policy,
    )
    assert outcome.is_safe is False
    assert any("max_commands_per_turn" in error for error in outcome.errors)
