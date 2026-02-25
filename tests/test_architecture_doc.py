from pathlib import Path


def test_architecture_doc_has_mermaid_and_key_sections() -> None:
    content = Path("docs/ARCHITECTURE.md").read_text(encoding="utf-8")
    assert "```mermaid" in content
    assert "Turn Lifecycle" in content
    assert "src/robot_brain/engine.py" in content
    assert "src/robot_brain/capability_registry.py" in content
    assert "src/robot_brain/replay.py" in content
    assert "src/robot_brain/prompt_compose.py" in content
    assert "ExecutionGuard" in content
    assert "delta context" in content
