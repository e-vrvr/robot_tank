from pathlib import Path


def test_freenove_runbook_contains_laptop_and_pi5_steps() -> None:
    doc = Path("docs/FREENOVE_PLACEHOLDER.md").read_text(encoding="utf-8")
    assert "Local Laptop Placeholder Runbook" in doc
    assert "Raspberry Pi 5 Placeholder Runbook" in doc
    assert "/hardware-status" in doc
    assert "RB_FREENOVE_ENABLED=true" in doc
