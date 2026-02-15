from robot_brain.executors.mock import MockExecutor


def test_mock_executor_dry_run_status() -> None:
    executor = MockExecutor()
    outcome = executor.execute([{"cmd": "STOP"}], dry_run=True)
    assert outcome.executed is True
    assert outcome.dry_run is True
    assert outcome.steps[0].status == "DRY_RUN"
    assert "would execute STOP" in outcome.steps[0].detail


def test_mock_executor_non_dry_run_simulates() -> None:
    executor = MockExecutor()
    outcome = executor.execute([{"cmd": "MOVE"}], dry_run=False)
    assert outcome.steps[0].status == "SIMULATED"
