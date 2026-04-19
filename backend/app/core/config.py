from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_EXTERNAL_CONFIGURATION_PATH = PROJECT_ROOT / "Configuration.txt"
DEFAULT_SCHEDULE_PATH = Path(__file__).resolve().with_name("market_calendar.json")

CONFIG_LINE_PATTERN = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$")


DEFAULT_MARKET_SCHEDULE: dict[str, Any] = {
    "timezone": "Africa/Abidjan",
    "default_session": {
        "open": "09:00",
        "close": "15:30",
    },
}


def _strip_config_value(raw_value: str) -> str:
    value = raw_value.split("#", 1)[0].strip()
    if not value:
        return ""
    if value[0] in {'"', "'"}:
        value = value[1:]
    if value and value[-1] in {'"', "'"}:
        value = value[:-1]
    return value.strip()


def _parse_external_configuration(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}

    parsed: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        match = CONFIG_LINE_PATTERN.match(raw_line)
        if not match:
            continue

        key, value = match.groups()
        clean = _strip_config_value(value)
        if clean:
            parsed[key] = clean

    return parsed


def _load_market_schedule(path: Path) -> dict[str, Any]:
    schedule: dict[str, Any] = {
        "timezone": DEFAULT_MARKET_SCHEDULE["timezone"],
        "default_session": dict(DEFAULT_MARKET_SCHEDULE["default_session"]),
    }

    if not path.exists():
        return schedule

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return schedule

    if isinstance(raw, dict):
        timezone = raw.get("timezone")
        if isinstance(timezone, str) and timezone:
            schedule["timezone"] = timezone

        default_session = raw.get("default_session")
        if isinstance(default_session, dict):
            open_time = default_session.get("open")
            close_time = default_session.get("close")
            if isinstance(open_time, str) and open_time:
                schedule["default_session"]["open"] = open_time
            if isinstance(close_time, str) and close_time:
                schedule["default_session"]["close"] = close_time

    return schedule


class Settings(BaseSettings):
    app_env: str = "development"
    app_name: str = "BRVM Analyst AI"
    app_version: str = "0.1.0"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    frontend_port: int = 3000
    log_level: str = "INFO"

    database_url: str = "postgresql+asyncpg://brvm:brvm@postgres:5432/brvm"
    alembic_database_url: str | None = None
    redis_url: str = "redis://redis:6379/0"
    raw_storage_path: str = "/tmp/brvm/storage/raw"
    realtime_enabled: bool = True
    realtime_poll_interval_minutes: int = 5
    realtime_llm_profile: str = "route_short"
    realtime_explain_enabled: bool = True

    openai_compat_base_url: str | None = None
    openai_compat_api_key: SecretStr | None = None
    openai_compat_min_output_tokens: int = 16
    openai_compat_timeout_seconds: int = 60
    local_embedding_model: str = "BAAI/bge-m3"

    anthropic_api_key: SecretStr | None = None
    google_api_key: SecretStr | None = None

    default_market_timezone: str | None = None
    brvm_session_open: str | None = None
    brvm_session_close: str | None = None
    market_schedule_path: str = str(DEFAULT_SCHEDULE_PATH)
    external_configuration_path: str = str(DEFAULT_EXTERNAL_CONFIGURATION_PATH)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @model_validator(mode="after")
    def hydrate_missing_values(self) -> "Settings":
        external_config = _parse_external_configuration(Path(self.external_configuration_path))

        if not self.openai_compat_base_url:
            self.openai_compat_base_url = external_config.get("base_url")
        if not self.openai_compat_api_key and external_config.get("api_key"):
            self.openai_compat_api_key = SecretStr(external_config["api_key"])

        if self.openai_compat_base_url:
            self.openai_compat_base_url = self.openai_compat_base_url.rstrip("/")

        if not self.alembic_database_url:
            self.alembic_database_url = self.database_url.replace("+asyncpg", "+psycopg")

        schedule = _load_market_schedule(Path(self.market_schedule_path))
        if not self.default_market_timezone:
            self.default_market_timezone = str(schedule["timezone"])
        if not self.brvm_session_open:
            self.brvm_session_open = str(schedule["default_session"]["open"])
        if not self.brvm_session_close:
            self.brvm_session_close = str(schedule["default_session"]["close"])

        return self

    @property
    def openai_compat_api_key_value(self) -> str | None:
        if not self.openai_compat_api_key:
            return None
        return self.openai_compat_api_key.get_secret_value()

    @property
    def anthropic_api_key_value(self) -> str | None:
        if not self.anthropic_api_key:
            return None
        return self.anthropic_api_key.get_secret_value()

    @property
    def google_api_key_value(self) -> str | None:
        if not self.google_api_key:
            return None
        return self.google_api_key.get_secret_value()

    def provider_state(self) -> dict[str, bool]:
        return {
            "openai_compat": bool(self.openai_compat_base_url and self.openai_compat_api_key_value),
            "anthropic": bool(self.anthropic_api_key_value),
            "google": bool(self.google_api_key_value),
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
