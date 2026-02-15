from pathlib import Path


def test_freenove_placeholder_doc_covers_logging_and_robot_name_flow() -> None:
    content = Path("docs/FREENOVE_PLACEHOLDER.md").read_text(encoding="utf-8")
    assert "incoming_input_received" in content
    assert "wake_phrase_processed" in content
    assert "/set-robot-name <name>" in content
    assert "Freenove Tank Robot Kit" in content
