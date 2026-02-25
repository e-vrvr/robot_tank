from pathlib import Path


def test_command_generation_prompt_has_freenove_safety_guidance() -> None:
    prompt = Path("prompts/command_generation.md").read_text(encoding="utf-8")
    assert "Freenove Tank Robot Kit" in prompt
    assert "MOVE default speed: 0.4" in prompt
    assert "TURN default speed: 0.3" in prompt
    assert "ambiguous or unsafe" in prompt
    assert "move ahead" in prompt
    assert "go forward" in prompt
    assert "always use key `cmd`" in prompt
    assert "Never use `type` inside command objects" in prompt


def test_fix_invalid_json_prompt_requires_cmd_key() -> None:
    prompt = Path("prompts/fix_invalid_json.md").read_text(encoding="utf-8")
    assert "commands[].cmd" in prompt
    assert "commands[].type" in prompt
