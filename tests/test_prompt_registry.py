from pathlib import Path

import pytest

from robot_brain.prompt_registry import PromptRegistry


def test_prompt_registry_load_and_get(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text(
        "---\nid: one\nversion: v1\n---\nPrompt one.\n", encoding="utf-8"
    )
    (tmp_path / "b.md").write_text(
        "---\nid: two\nversion: v1\n---\nPrompt two.\n", encoding="utf-8"
    )
    registry = PromptRegistry(tmp_path)
    registry.load()
    assert registry.get("one").body == "Prompt one."
    assert registry.get("two").version == "v1"


def test_prompt_registry_missing_id_raises(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text(
        "---\nid: one\nversion: v1\n---\nPrompt one.\n", encoding="utf-8"
    )
    registry = PromptRegistry(tmp_path)
    registry.load()
    with pytest.raises(KeyError):
        registry.get("missing")
