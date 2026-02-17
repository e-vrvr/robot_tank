import json
from pathlib import Path

from robot_brain.executors.mock import MockExecutor
from robot_brain.replay import DecisionReplayService


def test_replay_turn_returns_not_found_when_missing(tmp_path: Path) -> None:
    service = DecisionReplayService(
        audit_jsonl_path=tmp_path / "decisions.jsonl",
        executor=MockExecutor(),
    )
    result = service.replay_turn("turn-0001")
    assert result.found is False
    assert "No decision record found" in result.message


def test_replay_turn_executes_dry_run_for_valid_payload(tmp_path: Path) -> None:
    file_path = tmp_path / "decisions.jsonl"
    file_path.write_text(
        json.dumps(
            {
                "turn_id": "turn-0002",
                "produced_json": {
                    "schema_version": "1.0",
                    "type": "COMMAND_LIST",
                    "commands": [{"cmd": "STOP"}],
                    "assistant_message": "ok",
                },
            }
        )
        + "\n",
        encoding="utf-8",
    )
    service = DecisionReplayService(audit_jsonl_path=file_path, executor=MockExecutor())
    result = service.replay_turn("turn-0002")
    assert result.found is True
    assert result.execution_outcome is not None
    assert result.execution_outcome["dry_run"] is True
    assert result.execution_outcome["steps"][0]["status"] == "DRY_RUN"


def test_replay_turn_skips_when_payload_invalid(tmp_path: Path) -> None:
    file_path = tmp_path / "decisions.jsonl"
    file_path.write_text(
        json.dumps(
            {
                "turn_id": "turn-0003",
                "produced_json": {
                    "schema_version": "9.9",
                    "type": "COMMAND_LIST",
                    "commands": [{"cmd": "STOP"}],
                    "assistant_message": "ok",
                },
            }
        )
        + "\n",
        encoding="utf-8",
    )
    service = DecisionReplayService(audit_jsonl_path=file_path, executor=MockExecutor())
    result = service.replay_turn("turn-0003")
    assert result.found is True
    assert result.execution_outcome is None
    assert "invalid under current schema" in result.message
