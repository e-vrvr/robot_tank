import json
from pathlib import Path

from robot_brain.eval_runner import run_evals


def test_eval_runner_reports_passed_cases(tmp_path: Path) -> None:
    prompts_dir = tmp_path / "prompts"
    fixtures_dir = tmp_path / "fixtures"
    prompts_dir.mkdir()
    fixtures_dir.mkdir()
    _write_prompts(prompts_dir)
    _write_intent_fixture(
        fixtures_dir / "intent_golden.json",
        [{"id": "intent-1", "input": "move forward 30cm", "expected_intent": "ROBOT_ACTION"}],
    )
    _write_command_fixture(
        fixtures_dir / "command_golden.json",
        [
            {
                "id": "cmd-1",
                "input": "turn left 45",
                "expected_type": "COMMAND_LIST",
                "expected_commands": [{"cmd": "TURN", "direction": "left", "angle_deg": 45}],
            }
        ],
    )

    summary = run_evals(prompts_dir=prompts_dir, fixtures_dir=fixtures_dir)
    assert summary.total == 2
    assert summary.failed == 0
    assert summary.passed == 2


def test_eval_runner_reports_failures_for_mismatch(tmp_path: Path) -> None:
    prompts_dir = tmp_path / "prompts"
    fixtures_dir = tmp_path / "fixtures"
    prompts_dir.mkdir()
    fixtures_dir.mkdir()
    _write_prompts(prompts_dir)
    _write_intent_fixture(
        fixtures_dir / "intent_golden.json",
        [{"id": "intent-1", "input": "tell me a joke", "expected_intent": "ROBOT_ACTION"}],
    )
    _write_command_fixture(fixtures_dir / "command_golden.json", [])

    summary = run_evals(prompts_dir=prompts_dir, fixtures_dir=fixtures_dir)
    assert summary.total == 1
    assert summary.failed == 1
    assert summary.passed == 0


def _write_prompts(root: Path) -> None:
    (root / "intent_classification.md").write_text(
        "---\nid: intent_classification\nversion: v1\n---\nINTENT_CLASSIFICATION\n",
        encoding="utf-8",
    )
    (root / "command_generation.md").write_text(
        "---\nid: command_generation\nversion: v1\n---\nCOMMAND_GENERATION\n",
        encoding="utf-8",
    )
    (root / "fix_invalid_json.md").write_text(
        "---\nid: fix_invalid_json\nversion: v1\n---\nFIX_INVALID_JSON\n",
        encoding="utf-8",
    )
    (root / "smalltalk_response.md").write_text(
        "---\nid: smalltalk_response\nversion: v1\n---\nSMALLTALK\n",
        encoding="utf-8",
    )


def _write_intent_fixture(path: Path, payload) -> None:
    path.write_text(json.dumps(payload), encoding="utf-8")


def _write_command_fixture(path: Path, payload) -> None:
    path.write_text(json.dumps(payload), encoding="utf-8")
