import io
import json
import logging

from robot_brain.executors.freenove_placeholder import FreenovePlaceholderExecutor
from robot_brain.structured_logging import JsonFormatter


def test_placeholder_executor_maps_all_supported_commands_in_dry_run() -> None:
    commands = [
        {"cmd": "MOVE", "direction": "forward", "distance_cm": 15, "speed": 0.4},
        {"cmd": "TURN", "direction": "right", "angle_deg": 90, "speed": 0.3},
        {"cmd": "WAIT", "duration_ms": 250},
        {"cmd": "SAY", "text": "done"},
        {"cmd": "STOP"},
    ]
    executor = FreenovePlaceholderExecutor(
        pin_profile="freenove_tank_default",
        pwm_min=0.2,
        pwm_max=0.8,
    )
    outcome = executor.execute(commands, dry_run=True)
    assert outcome.executed is True
    assert outcome.dry_run is True
    assert len(outcome.steps) > 0
    assert all(step.status == "DRY_RUN" for step in outcome.steps)
    assert any(step.command["op"] == "MOVE_DISTANCE_CM" for step in outcome.steps)
    assert any(step.command["op"] == "TURN_ANGLE_DEG" for step in outcome.steps)
    assert any(step.command["op"] == "PAUSE_MS" for step in outcome.steps)
    assert any(step.command["op"] == "SAY_TEXT" for step in outcome.steps)


def test_placeholder_executor_non_dry_run_still_simulates() -> None:
    executor = FreenovePlaceholderExecutor(
        pin_profile="freenove_tank_default",
        pwm_min=0.2,
        pwm_max=0.8,
    )
    outcome = executor.execute([{"cmd": "STOP"}], dry_run=False)
    assert outcome.steps[0].status == "PLACEHOLDER_SIMULATION"


def test_placeholder_executor_logs_arrived_commands_and_operations() -> None:
    stream = io.StringIO()
    logger = logging.getLogger("freenove_placeholder_test_logger")
    logger.handlers = []
    logger.propagate = False
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

    executor = FreenovePlaceholderExecutor(
        pin_profile="freenove_tank_default",
        pwm_min=0.2,
        pwm_max=0.8,
        logger=logger,
    )
    executor.execute([{"cmd": "STOP"}], dry_run=True)

    lines = [line for line in stream.getvalue().splitlines() if line.strip()]
    events = [json.loads(line)["event"] for line in lines]
    assert "freenove_commands_arrived" in events
    assert "freenove_operations_planned" in events
