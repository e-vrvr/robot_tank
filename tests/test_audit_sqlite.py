import json
import sqlite3
from pathlib import Path

from robot_brain.audit import SQLiteAuditSink


def test_sqlite_audit_sink_creates_and_writes(tmp_path: Path) -> None:
    db_path = tmp_path / "audit.db"
    sink = SQLiteAuditSink(db_path)

    sink.write(
        {
            "timestamp_utc": "2026-02-15T00:00:00.000+00:00",
            "session_id": "s1",
            "turn_id": "t1",
            "value": 123,
        }
    )

    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT timestamp_utc, session_id, turn_id, record_json FROM decision_records"
        ).fetchone()

    assert row is not None
    assert row[0] == "2026-02-15T00:00:00.000+00:00"
    assert row[1] == "s1"
    assert row[2] == "t1"
    stored = json.loads(row[3])
    assert stored["value"] == 123
