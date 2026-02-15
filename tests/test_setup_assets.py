from pathlib import Path


def test_env_example_contains_required_keys() -> None:
    content = Path(".env.example").read_text(encoding="utf-8")
    assert "RB_PROVIDER_KIND" in content
    assert "RB_DRY_RUN_DEFAULT" in content
    assert "RB_FREENOVE_ENABLED" in content
    assert "OLLAMA_MODEL" in content
    assert "OPENAI_API_KEY" in content


def test_runtime_toml_and_makefile_exist() -> None:
    runtime_toml = Path("config/runtime.toml").read_text(encoding="utf-8")
    makefile = Path("Makefile").read_text(encoding="utf-8")
    assert "[app]" in runtime_toml
    assert "[provider]" in runtime_toml
    assert "[hardware]" in runtime_toml
    assert "run:" in makefile
    assert "test:" in makefile
