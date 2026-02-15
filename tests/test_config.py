from pathlib import Path

from robot_brain.config import load_env_file
from robot_brain.config import load_runtime_config


def test_load_env_file_parses_key_value_lines(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "# comment\nRB_PROVIDER_KIND=local\nOPENAI_API_KEY='abc'\n", encoding="utf-8"
    )
    values = load_env_file(env_file)
    assert values["RB_PROVIDER_KIND"] == "local"
    assert values["OPENAI_API_KEY"] == "abc"


def test_runtime_config_defaults_when_files_missing(tmp_path: Path, monkeypatch) -> None:
    for key in (
        "RB_PROVIDER_KIND",
        "RB_DRY_RUN_DEFAULT",
        "RB_MAX_HISTORY_MESSAGES",
        "RB_TEMPERATURE",
        "RB_AUDIT_JSONL_PATH",
        "RB_AUDIT_SQLITE_ENABLED",
        "RB_AUDIT_SQLITE_PATH",
        "OPENAI_BASE_URL",
        "OPENAI_MODEL",
        "OPENAI_API_KEY",
        "OLLAMA_BASE_URL",
        "OLLAMA_MODEL",
    ):
        monkeypatch.delenv(key, raising=False)

    config = load_runtime_config(
        config_path=tmp_path / "missing.toml", env_path=tmp_path / ".env"
    )
    assert config.provider_kind == "ollama"
    assert config.dry_run_default is True
    assert config.audit_jsonl_path == "logs/decisions.jsonl"
    assert config.ollama_base_url == "http://localhost:11434"
    assert config.ollama_model == "qwen2.5:7b"


def test_runtime_config_toml_then_env_override(tmp_path: Path, monkeypatch) -> None:
    config_file = tmp_path / "runtime.toml"
    config_file.write_text(
        (
            "[app]\n"
            "dry_run_default = false\n"
            "max_history_messages = 5\n"
            "temperature = 0.3\n"
            "[provider]\n"
            "kind = \"openai\"\n"
            "openai_model = \"gpt-x\"\n"
            "[audit]\n"
            "jsonl_path = \"logs/custom.jsonl\"\n"
            "sqlite_enabled = true\n"
        ),
        encoding="utf-8",
    )
    env_file = tmp_path / ".env"
    env_file.write_text("RB_PROVIDER_KIND=local\nRB_DRY_RUN_DEFAULT=true\n", encoding="utf-8")

    monkeypatch.delenv("RB_PROVIDER_KIND", raising=False)
    monkeypatch.delenv("RB_DRY_RUN_DEFAULT", raising=False)
    monkeypatch.delenv("OLLAMA_MODEL", raising=False)

    config = load_runtime_config(config_path=config_file, env_path=env_file)
    assert config.provider_kind == "local"
    assert config.dry_run_default is True
    assert config.max_history_messages == 5
    assert config.openai_model == "gpt-x"
    assert config.audit_sqlite_enabled is True


def test_runtime_config_accepts_ollama_env_overrides(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    monkeypatch.setenv("OLLAMA_MODEL", "llama3.1:8b")
    config = load_runtime_config(
        config_path=tmp_path / "missing.toml", env_path=tmp_path / ".env"
    )
    assert config.ollama_base_url == "http://127.0.0.1:11434"
    assert config.ollama_model == "llama3.1:8b"
