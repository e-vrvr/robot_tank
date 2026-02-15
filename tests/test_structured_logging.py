import io
import json
import logging

from robot_brain.structured_logging import JsonFormatter
from robot_brain.structured_logging import log_event


def test_json_formatter_outputs_structured_line() -> None:
    stream = io.StringIO()
    logger = logging.getLogger("robot_brain_test_logger")
    logger.handlers = []
    logger.propagate = False
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

    log_event(
        logger,
        event="turn_started",
        session_id="s1",
        turn_id="t1",
        message="Handling turn.",
        details={"dry_run": True},
    )

    line = stream.getvalue().strip()
    payload = json.loads(line)
    assert payload["event"] == "turn_started"
    assert payload["session_id"] == "s1"
    assert payload["turn_id"] == "t1"
    assert payload["dry_run"] is True
