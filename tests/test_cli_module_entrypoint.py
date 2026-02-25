from pathlib import Path


def test_cli_module_has_main_entrypoint_guard() -> None:
    content = Path("src/robot_brain/cli.py").read_text(encoding="utf-8")
    assert 'if __name__ == "__main__":' in content
    assert "main()" in content
