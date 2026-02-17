from pathlib import Path

import pytest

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
        "RB_PROVIDER_FALLBACK_ENABLED",
        "RB_PROVIDER_FALLBACK_KIND",
        "RB_PROVIDER_TIMEOUT_SECONDS",
        "RB_DRY_RUN_DEFAULT",
        "RB_ROBOT_PROFILE",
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
        "RB_FREENOVE_ENABLED",
        "RB_FREENOVE_PIN_PROFILE",
        "RB_FREENOVE_PWM_MIN",
        "RB_FREENOVE_PWM_MAX",
    ):
        monkeypatch.delenv(key, raising=False)

    config = load_runtime_config(
        config_path=tmp_path / "missing.toml", env_path=tmp_path / ".env"
    )
    assert config.provider_kind == "ollama"
    assert config.provider_fallback_enabled is True
    assert config.provider_fallback_kind == "local"
    assert config.provider_timeout_seconds == 30
    assert config.dry_run_default is True
    assert config.robot_profile_id == "default"
    assert config.audit_jsonl_path == "logs/decisions.jsonl"
    assert config.ollama_base_url == "http://localhost:11434"
    assert config.ollama_model == "qwen2.5:7b"
    assert config.freenove_placeholder_enabled is False
    assert config.freenove_pin_profile == "freenove_tank_default"
    assert config.freenove_pwm_min == 0.2
    assert config.freenove_pwm_max == 0.8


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
            "fallback_enabled = false\n"
            "fallback_kind = \"local\"\n"
            "timeout_seconds = 15\n"
            "openai_model = \"gpt-x\"\n"
            "[audit]\n"
            "jsonl_path = \"logs/custom.jsonl\"\n"
            "sqlite_enabled = true\n"
            "[hardware]\n"
            "freenove_placeholder_enabled = true\n"
            "freenove_pin_profile = \"pi5_rev_a\"\n"
            "freenove_pwm_min = 0.25\n"
            "freenove_pwm_max = 0.75\n"
        ),
        encoding="utf-8",
    )
    env_file = tmp_path / ".env"
    env_file.write_text("RB_PROVIDER_KIND=local\nRB_DRY_RUN_DEFAULT=true\n", encoding="utf-8")

    monkeypatch.delenv("RB_PROVIDER_KIND", raising=False)
    monkeypatch.delenv("RB_PROVIDER_FALLBACK_ENABLED", raising=False)
    monkeypatch.delenv("RB_DRY_RUN_DEFAULT", raising=False)
    monkeypatch.delenv("OLLAMA_MODEL", raising=False)

    config = load_runtime_config(config_path=config_file, env_path=env_file)
    assert config.provider_kind == "local"
    assert config.provider_fallback_enabled is False
    assert config.provider_fallback_kind == "local"
    assert config.provider_timeout_seconds == 15
    assert config.dry_run_default is True
    assert config.max_history_messages == 5
    assert config.openai_model == "gpt-x"
    assert config.audit_sqlite_enabled is True
    assert config.freenove_placeholder_enabled is True
    assert config.freenove_pin_profile == "pi5_rev_a"
    assert config.freenove_pwm_min == 0.25
    assert config.freenove_pwm_max == 0.75


def test_runtime_config_accepts_ollama_env_overrides(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    monkeypatch.setenv("OLLAMA_MODEL", "llama3.1:8b")
    config = load_runtime_config(
        config_path=tmp_path / "missing.toml", env_path=tmp_path / ".env"
    )
    assert config.ollama_base_url == "http://127.0.0.1:11434"
    assert config.ollama_model == "llama3.1:8b"


def test_runtime_config_accepts_freenove_env_overrides(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("RB_FREENOVE_ENABLED", "true")
    monkeypatch.setenv("RB_FREENOVE_PIN_PROFILE", "pi5_rev_b")
    monkeypatch.setenv("RB_FREENOVE_PWM_MIN", "0.3")
    monkeypatch.setenv("RB_FREENOVE_PWM_MAX", "0.9")
    config = load_runtime_config(
        config_path=tmp_path / "missing.toml", env_path=tmp_path / ".env"
    )
    assert config.freenove_placeholder_enabled is True
    assert config.freenove_pin_profile == "pi5_rev_b"
    assert config.freenove_pwm_min == 0.3
    assert config.freenove_pwm_max == 0.9


def test_runtime_config_accepts_robot_profile_override(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("RB_ROBOT_PROFILE", "pi5_rev_b")
    config = load_runtime_config(
        config_path=tmp_path / "missing.toml", env_path=tmp_path / ".env"
    )
    assert config.robot_profile_id == "pi5_rev_b"


def test_runtime_config_rejects_invalid_freenove_pwm_range(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("RB_FREENOVE_PWM_MIN", "0.8")
    monkeypatch.setenv("RB_FREENOVE_PWM_MAX", "0.2")
    with pytest.raises(ValueError, match="freenove_pwm_min must be <= freenove_pwm_max"):
        load_runtime_config(config_path=tmp_path / "missing.toml", env_path=tmp_path / ".env")
