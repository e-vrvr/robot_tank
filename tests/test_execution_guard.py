from robot_brain.execution_guard import ExecutionGuard


def test_execution_guard_allows_first_action() -> None:
    guard = ExecutionGuard(min_action_interval_ms=300, dedup_window_ms=2_000)
    decision = guard.evaluate([{"cmd": "STOP"}])
    assert decision.is_allowed is True


def test_execution_guard_blocks_cooldown_until_interval_elapsed() -> None:
    guard = ExecutionGuard(min_action_interval_ms=100_000, dedup_window_ms=2_000)
    commands = [{"cmd": "STOP"}]
    guard.mark_executed(commands)
    decision = guard.evaluate([{"cmd": "MOVE", "direction": "forward", "distance_cm": 20, "speed": 0.4}])
    assert decision.is_allowed is False
    assert decision.kind == "COOLDOWN"
    assert "cooldown" in decision.reason.lower()


def test_execution_guard_blocks_duplicate_commands_inside_window() -> None:
    guard = ExecutionGuard(min_action_interval_ms=0, dedup_window_ms=100_000)
    commands = [{"cmd": "TURN", "direction": "left", "angle_deg": 45, "speed": 0.3}]
    guard.mark_executed(commands)
    decision = guard.evaluate(commands)
    assert decision.is_allowed is False
    assert decision.kind == "DEDUP"
    assert "duplicate" in decision.reason.lower()
