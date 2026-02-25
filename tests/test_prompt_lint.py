from pathlib import Path

from robot_brain.prompt_lint import lint_prompts


def test_prompt_lint_passes_for_valid_required_prompts(tmp_path: Path) -> None:
    _write_prompt(tmp_path, "system_base", "v1", "ROBOT BRAIN")
    _write_prompt(tmp_path, "intent_classification", "v1", "INTENT_CLASSIFICATION")
    _write_prompt(tmp_path, "command_generation", "v1", "COMMAND_GENERATION")
    _write_prompt(tmp_path, "fix_invalid_json", "v1", "FIX_INVALID_JSON")
    _write_prompt(tmp_path, "smalltalk_response", "v1", "SMALLTALK")

    result = lint_prompts(tmp_path)
    assert result.ok is True
    assert result.issues == []


def test_prompt_lint_detects_missing_required_prompt(tmp_path: Path) -> None:
    _write_prompt(tmp_path, "system_base", "v1", "ROBOT BRAIN")
    _write_prompt(tmp_path, "intent_classification", "v1", "INTENT_CLASSIFICATION")
    _write_prompt(tmp_path, "command_generation", "v1", "COMMAND_GENERATION")
    _write_prompt(tmp_path, "fix_invalid_json", "v1", "FIX_INVALID_JSON")

    result = lint_prompts(tmp_path)
    assert result.ok is False
    assert any("Required prompt id is missing" in issue.message for issue in result.issues)


def test_prompt_lint_detects_duplicate_prompt_ids(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text(
        "---\nid: command_generation\nversion: v1\n---\nCOMMAND_GENERATION\n",
        encoding="utf-8",
    )
    (tmp_path / "b.md").write_text(
        "---\nid: command_generation\nversion: v2\n---\nCOMMAND_GENERATION\n",
        encoding="utf-8",
    )
    _write_prompt(tmp_path, "system_base", "v1", "ROBOT BRAIN")
    _write_prompt(tmp_path, "intent_classification", "v1", "INTENT_CLASSIFICATION")
    _write_prompt(tmp_path, "fix_invalid_json", "v1", "FIX_INVALID_JSON")
    _write_prompt(tmp_path, "smalltalk_response", "v1", "SMALLTALK")

    result = lint_prompts(tmp_path)
    assert result.ok is False
    assert any("Duplicate prompt id" in issue.message for issue in result.issues)


def _write_prompt(root: Path, prompt_id: str, version: str, marker: str) -> None:
    file_path = root / f"{prompt_id}.md"
    file_path.write_text(
        f"---\nid: {prompt_id}\nversion: {version}\n---\n{marker}\n",
        encoding="utf-8",
    )
