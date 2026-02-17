"""Runtime configuration loading from TOML and .env."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class RuntimeConfig:
    provider_kind: str = "ollama"
    provider_fallback_enabled: bool = True
    provider_fallback_kind: str = "local"
    provider_timeout_seconds: int = 30
    robot_profile_id: str = "default"
    dry_run_default: bool = True
    max_history_messages: int = 12
    temperature: float = 0.0
    audit_jsonl_path: str = "logs/decisions.jsonl"
    audit_sqlite_enabled: bool = False
    audit_sqlite_path: str = "logs/audit.db"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b"
    openai_base_url: str = "https://api.openai.com"
    openai_model: str = "gpt-4o-mini"
    openai_api_key: str | None = None
    freenove_placeholder_enabled: bool = False
    freenove_pin_profile: str = "freenove_tank_default"
    freenove_pwm_min: float = 0.2
    freenove_pwm_max: float = 0.8


def load_runtime_config(
    *, config_path: str | Path = "config/runtime.toml", env_path: str | Path = ".env"
) -> RuntimeConfig:
    config = RuntimeConfig()

    toml_payload = _load_toml_if_exists(config_path)
    _apply_toml(config, toml_payload)

    env_from_file = load_env_file(env_path)
    _apply_env(config, env_from_file)
    _apply_env(config, dict(os.environ))
    _validate(config)
    return config


def load_env_file(path: str | Path) -> dict[str, str]:
    file_path = Path(path)
    if not file_path.exists():
        return {}

    values: dict[str, str] = {}
    for raw in file_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def _load_toml_if_exists(path: str | Path) -> dict[str, Any]:
    file_path = Path(path)
    if not file_path.exists():
        return {}
    return tomllib.loads(file_path.read_text(encoding="utf-8"))


def _apply_toml(config: RuntimeConfig, payload: dict[str, Any]) -> None:
    app = payload.get("app", {})
    provider = payload.get("provider", {})
    audit = payload.get("audit", {})
    hardware = payload.get("hardware", {})

    if "dry_run_default" in app:
        config.dry_run_default = bool(app["dry_run_default"])
    if "max_history_messages" in app:
        config.max_history_messages = int(app["max_history_messages"])
    if "temperature" in app:
        config.temperature = float(app["temperature"])

    if "kind" in provider:
        config.provider_kind = str(provider["kind"])
    if "fallback_enabled" in provider:
        config.provider_fallback_enabled = bool(provider["fallback_enabled"])
    if "fallback_kind" in provider:
        config.provider_fallback_kind = str(provider["fallback_kind"])
    if "timeout_seconds" in provider:
        config.provider_timeout_seconds = int(provider["timeout_seconds"])
    if "openai_base_url" in provider:
        config.openai_base_url = str(provider["openai_base_url"])
    if "openai_model" in provider:
        config.openai_model = str(provider["openai_model"])
    if "ollama_base_url" in provider:
        config.ollama_base_url = str(provider["ollama_base_url"])
    if "ollama_model" in provider:
        config.ollama_model = str(provider["ollama_model"])

    if "jsonl_path" in audit:
        config.audit_jsonl_path = str(audit["jsonl_path"])
    if "sqlite_enabled" in audit:
        config.audit_sqlite_enabled = bool(audit["sqlite_enabled"])
    if "sqlite_path" in audit:
        config.audit_sqlite_path = str(audit["sqlite_path"])

    if "freenove_placeholder_enabled" in hardware:
        config.freenove_placeholder_enabled = bool(hardware["freenove_placeholder_enabled"])
    if "robot_profile" in hardware:
        config.robot_profile_id = str(hardware["robot_profile"])
    if "freenove_pin_profile" in hardware:
        config.freenove_pin_profile = str(hardware["freenove_pin_profile"])
    if "freenove_pwm_min" in hardware:
        config.freenove_pwm_min = float(hardware["freenove_pwm_min"])
    if "freenove_pwm_max" in hardware:
        config.freenove_pwm_max = float(hardware["freenove_pwm_max"])


def _apply_env(config: RuntimeConfig, env: dict[str, str]) -> None:
    if "RB_PROVIDER_KIND" in env:
        config.provider_kind = env["RB_PROVIDER_KIND"].strip()
    if "RB_PROVIDER_FALLBACK_ENABLED" in env:
        config.provider_fallback_enabled = _to_bool(
            env["RB_PROVIDER_FALLBACK_ENABLED"], fallback=True
        )
    if "RB_PROVIDER_FALLBACK_KIND" in env:
        config.provider_fallback_kind = env["RB_PROVIDER_FALLBACK_KIND"].strip()
    if "RB_PROVIDER_TIMEOUT_SECONDS" in env:
        config.provider_timeout_seconds = int(env["RB_PROVIDER_TIMEOUT_SECONDS"])
    if "RB_DRY_RUN_DEFAULT" in env:
        config.dry_run_default = _to_bool(env["RB_DRY_RUN_DEFAULT"], fallback=True)
    if "RB_ROBOT_PROFILE" in env:
        config.robot_profile_id = env["RB_ROBOT_PROFILE"].strip()
    if "RB_MAX_HISTORY_MESSAGES" in env:
        config.max_history_messages = int(env["RB_MAX_HISTORY_MESSAGES"])
    if "RB_TEMPERATURE" in env:
        config.temperature = float(env["RB_TEMPERATURE"])
    if "RB_AUDIT_JSONL_PATH" in env:
        config.audit_jsonl_path = env["RB_AUDIT_JSONL_PATH"].strip()
    if "RB_AUDIT_SQLITE_ENABLED" in env:
        config.audit_sqlite_enabled = _to_bool(
            env["RB_AUDIT_SQLITE_ENABLED"], fallback=False
        )
    if "RB_AUDIT_SQLITE_PATH" in env:
        config.audit_sqlite_path = env["RB_AUDIT_SQLITE_PATH"].strip()
    if "OPENAI_BASE_URL" in env:
        config.openai_base_url = env["OPENAI_BASE_URL"].strip()
    if "OPENAI_MODEL" in env:
        config.openai_model = env["OPENAI_MODEL"].strip()
    if "OPENAI_API_KEY" in env:
        config.openai_api_key = env["OPENAI_API_KEY"].strip()
    if "OLLAMA_BASE_URL" in env:
        config.ollama_base_url = env["OLLAMA_BASE_URL"].strip()
    if "OLLAMA_MODEL" in env:
        config.ollama_model = env["OLLAMA_MODEL"].strip()
    if "RB_FREENOVE_ENABLED" in env:
        config.freenove_placeholder_enabled = _to_bool(
            env["RB_FREENOVE_ENABLED"], fallback=False
        )
    if "RB_FREENOVE_PIN_PROFILE" in env:
        config.freenove_pin_profile = env["RB_FREENOVE_PIN_PROFILE"].strip()
    if "RB_FREENOVE_PWM_MIN" in env:
        config.freenove_pwm_min = float(env["RB_FREENOVE_PWM_MIN"])
    if "RB_FREENOVE_PWM_MAX" in env:
        config.freenove_pwm_max = float(env["RB_FREENOVE_PWM_MAX"])


def _to_bool(value: str, *, fallback: bool) -> bool:
    value = value.strip().lower()
    if value in {"1", "true", "yes", "on"}:
        return True
    if value in {"0", "false", "no", "off"}:
        return False
    return fallback


def _validate(config: RuntimeConfig) -> None:
    if config.provider_timeout_seconds <= 0:
        raise ValueError("provider_timeout_seconds must be > 0.")
    if not (0 <= config.freenove_pwm_min <= 1):
        raise ValueError("freenove_pwm_min must be within [0, 1].")
    if not (0 <= config.freenove_pwm_max <= 1):
        raise ValueError("freenove_pwm_max must be within [0, 1].")
    if config.freenove_pwm_min > config.freenove_pwm_max:
        raise ValueError("freenove_pwm_min must be <= freenove_pwm_max.")
