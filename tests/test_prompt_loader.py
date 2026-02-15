from pathlib import Path

import pytest

from robot_brain.prompt_loader import PromptFormatError
from robot_brain.prompt_loader import load_prompt_file
from robot_brain.prompt_loader import parse_prompt_text


def test_parse_prompt_text_success() -> None:
    text = (
        "---\n"
        "id: classify_intent\n"
        "version: v1\n"
        "---\n"
        "Classify this user request.\n"
    )
    prompt = parse_prompt_text(text, source="test")
    assert prompt.prompt_id == "classify_intent"
    assert prompt.version == "v1"
    assert prompt.body == "Classify this user request."
    assert len(prompt.sha256) == 64


def test_parse_prompt_text_requires_markers() -> None:
    text = "id: x\nversion: v1\nbody"
    with pytest.raises(PromptFormatError):
        parse_prompt_text(text, source="broken")


def test_parse_prompt_text_requires_required_fields() -> None:
    text = "---\nid: only_id\n---\nbody"
    with pytest.raises(PromptFormatError):
        parse_prompt_text(text, source="broken")


def test_load_prompt_file_reads_from_disk(tmp_path: Path) -> None:
    prompt_file = tmp_path / "test_prompt.md"
    prompt_file.write_text(
        "---\n"
        "id: cmd_gen\n"
        "version: v2\n"
        "---\n"
        "Generate commands.\n",
        encoding="utf-8",
    )
    prompt = load_prompt_file(prompt_file)
    assert prompt.path == str(prompt_file)
    assert prompt.prompt_id == "cmd_gen"
