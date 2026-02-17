from pathlib import Path


def test_makefile_includes_verify_target() -> None:
    content = Path("Makefile").read_text(encoding="utf-8")
    assert "verify:" in content
    assert "python -m robot_brain.prompt_lint" in content
    assert "python3 -m compileall -q src tests" in content
    assert "python -m pytest -q" in content
