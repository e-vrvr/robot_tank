import json
from pathlib import Path

from robot_brain.audit import DecisionRecord
from robot_brain.audit import JsonlAuditSink
from robot_brain.models import PromptRef


def test_decision_record_to_dict_contains_required_fields() -> None:
    record = DecisionRecord.create(session_id="s1", turn_id="t1", user_input="move")
    record.prompts = [PromptRef(prompt_id="classify", version="v1", sha256="abc123")]
    payload = record.to_dict()
    assert payload["session_id"] == "s1"
    assert payload["turn_id"] == "t1"
    assert payload["user_input"] == "move"
    assert payload["prompts"][0]["prompt_id"] == "classify"


def test_jsonl_audit_sink_writes_one_line_per_record(tmp_path: Path) -> None:
    log_file = tmp_path / "decisions.jsonl"
    sink = JsonlAuditSink(log_file)

    sink.write({"session_id": "s1", "turn_id": "t1", "event": "one"})
    sink.write({"session_id": "s1", "turn_id": "t2", "event": "two"})

    lines = log_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0])["turn_id"] == "t1"
    assert json.loads(lines[1])["event"] == "two"
