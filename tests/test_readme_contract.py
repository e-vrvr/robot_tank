from pathlib import Path


def test_readme_mentions_cli_commands_and_mermaid() -> None:
    readme = Path("README.md").read_text(encoding="utf-8")
    assert "```mermaid" in readme
    assert "/reload-prompts" in readme
    assert "/set-robot-name <name>" in readme
    assert "/replay <turn_id>" in readme
    assert "/trace on|off" in readme
    assert "prompts/system_base.md" in readme
    assert "LLMProvider.complete" in readme
    assert "Ollama" in readme
    assert "eval_runner" in readme
    assert "delta mode" in readme
    assert "repeat previous commands" in readme
