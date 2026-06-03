from __future__ import annotations

import json
import re
import sys
from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from typing import Any

from pydantic import AliasChoices, Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[4]
CODEBASE_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_ENV_FILE = CODEBASE_ROOT / ".env"
DEFAULT_EXTERNAL_CONFIGURATION_PATH = PROJECT_ROOT / "Configuration.txt"
DEFAULT_SCHEDULE_PATH = Path(__file__).resolve().with_name("market_calendar.json")

CONFIG_LINE_PATTERN = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$")


DEFAULT_DATABASE_URL = "postgresql+asyncpg://brvm:brvm@postgres:5432/brvm"
DEFAULT_ALEMBIC_DATABASE_URL = "postgresql+psycopg://brvm:brvm@postgres:5432/brvm"
LOCAL_ENVIRONMENTS = {"development", "dev", "local", "test"}
VALID_COOKIE_SAMESITE = {"lax", "strict", "none"}
VALID_RUNTIME_ROLES = {"auto", "web", "worker"}
VALID_FEEXPAY_ENVIRONMENTS = {"sandbox", "live"}
VALID_FEDAPAY_ENVIRONMENTS = VALID_FEEXPAY_ENVIRONMENTS
VALID_FEEXPAY_PAYMENT_METHODS = {"MOBILE", "CARD", "ALL"}
DEFAULT_FEEXPAY_API_BASE_URL = "https://api.feexpay.me"


DEFAULT_MARKET_SCHEDULE: dict[str, Any] = {
    "timezone": "Africa/Abidjan",
    "default_session": {
        "open": "09:00",
        "close": "15:30",
    },
}


def _normalize_string_list(value: str | list[str] | tuple[str, ...] | None) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        raw_items = value.split(",")
    else:
        raw_items = list(value)

    items: list[str] = []
    for raw in raw_items:
        clean = str(raw).strip()
        if clean:
            items.append(clean)
    return items


def _normalize_origin(value: str | None) -> str | None:
    if value is None:
        return None

    candidate = value.strip().rstrip("/")
    if not candidate:
        return None

    parsed = urlsplit(candidate)
    if parsed.scheme and parsed.netloc:
        return urlunsplit((parsed.scheme, parsed.netloc, "", "", ""))
    return candidate


def _is_placeholder_secret(value: str | None) -> bool:
    candidate = str(value or "").strip().lower()
    if not candidate:
        return True
    return candidate.startswith("change-me") or candidate in {"brvm-admin", "replace-me"}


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


def _normalize_database_url(raw_url: str, *, async_mode: bool) -> str:
    value = raw_url.strip()
    if not value:
        return value

    if value.startswith('postgres://'):
        value = f"postgresql://{value[len('postgres://') :]}"

    if value.startswith('postgresql+asyncpg://'):
        if not async_mode:
            value = f"postgresql+psycopg://{value[len('postgresql+asyncpg://') :]}"
    elif value.startswith('postgresql+psycopg://'):
        if async_mode:
            value = f"postgresql+asyncpg://{value[len('postgresql+psycopg://') :]}"
    elif value.startswith('postgresql://'):
        driver = 'asyncpg' if async_mode else 'psycopg'
        value = f"postgresql+{driver}://{value[len('postgresql://') :]}"

    parsed = urlsplit(value)
    query_items = []
    for key, item_value in parse_qsl(parsed.query, keep_blank_values=True):
        if async_mode and key == 'sslmode':
            query_items.append(('ssl', item_value))
        else:
            query_items.append((key, item_value))

    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urlencode(query_items), parsed.fragment))


def _detect_runtime_role(default_role: str) -> str:
    normalized_default = default_role.strip().lower() or "auto"
    if normalized_default != "auto":
        return normalized_default

    argv0 = Path(sys.argv[0] or "").as_posix().lower()
    if argv0.startswith("scripts/") or "/scripts/" in argv0 or argv0.endswith("/scheduler.py"):
        return "worker"
    return "web"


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
    runtime_role: str = "auto"
    app_env: str = "development"
    app_name: str = "BRVM Analyst AI"
    app_version: str = "0.1.0"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    frontend_port: int = 3000
    log_level: str = "INFO"
    cors_allowed_origins: list[str] | str = ["http://localhost:3000"]

    database_url: str = DEFAULT_DATABASE_URL
    alembic_database_url: str | None = None
    supabase_database_url: str | None = None
    supabase_direct_url: str | None = None
    redis_url: str = "redis://redis:6379/0"
    raw_storage_path: str = "/tmp/brvm/storage/raw"
    realtime_enabled: bool = True
    realtime_poll_interval_minutes: int = 5
    realtime_llm_profile: str = "route_short"
    realtime_explain_enabled: bool = True
    document_refresh_enabled: bool = True
    document_refresh_interval_minutes: int = 60
    price_refresh_interval_minutes: int = 1440
    financial_refresh_interval_minutes: int = 1440
    admin_api_secret: str = "brvm-admin"
    service_api_secret: str = "change-me-service"
    app_session_cookie_name: str = "brvm_session"
    app_session_ttl_hours: int = 168
    app_session_cookie_secure: bool | None = None
    app_session_cookie_domain: str | None = None
    app_session_cookie_samesite: str = "lax"
    app_default_plan_code: str = "standard"
    auth_admin_emails: list[str] | str = []
    auth_trusted_origins: list[str] | str = []
    auth_password_reset_redirect_url: str | None = None
    app_public_base_url: str | None = None
    billing_default_currency_iso: str = "XOF"
    billing_subscription_period_days: int = 30
    billing_grace_period_days: int = 3

    fedapay_environment: str = Field(
        default="sandbox",
        validation_alias=AliasChoices(
            "fedapay_environment",
            "feexpay_environment",
            "FEDAPAY_ENVIRONMENT",
            "FEEXPAY_ENVIRONMENT",
        ),
    )
    fedapay_api_base_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "fedapay_api_base_url",
            "feexpay_api_base_url",
            "FEDAPAY_API_BASE_URL",
            "FEEXPAY_API_BASE_URL",
        ),
    )
    fedapay_secret_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "fedapay_secret_key",
            "feexpay_api_key",
            "FEDAPAY_SECRET_KEY",
            "FEEXPAY_API_KEY",
        ),
    )
    fedapay_webhook_secret: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "fedapay_webhook_secret",
            "feexpay_webhook_secret",
            "FEDAPAY_WEBHOOK_SECRET",
            "FEEXPAY_WEBHOOK_SECRET",
        ),
    )
    fedapay_webhook_tolerance_seconds: int = Field(
        default=300,
        validation_alias=AliasChoices(
            "fedapay_webhook_tolerance_seconds",
            "feexpay_webhook_tolerance_seconds",
            "FEDAPAY_WEBHOOK_TOLERANCE_SECONDS",
            "FEEXPAY_WEBHOOK_TOLERANCE_SECONDS",
        ),
    )
    feexpay_shop_id: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "fedapay_shop_id",
            "feexpay_shop_id",
            "FEDAPAY_SHOP_ID",
            "FEEXPAY_SHOP_ID",
        ),
    )
    feexpay_payment_range: str = Field(
        default="ALL",
        validation_alias=AliasChoices(
            "fedapay_payment_range",
            "feexpay_payment_range",
            "FEDAPAY_PAYMENT_RANGE",
            "FEEXPAY_PAYMENT_RANGE",
        ),
    )
    feexpay_payment_method: str = Field(
        default="ALL",
        validation_alias=AliasChoices(
            "fedapay_payment_method",
            "feexpay_payment_method",
            "FEDAPAY_PAYMENT_METHOD",
            "FEEXPAY_PAYMENT_METHOD",
        ),
    )
    feexpay_checkout_expire_in_seconds: int = Field(
        default=86400,
        validation_alias=AliasChoices(
            "fedapay_checkout_expire_in_seconds",
            "feexpay_checkout_expire_in_seconds",
            "FEDAPAY_CHECKOUT_EXPIRE_IN_SECONDS",
            "FEEXPAY_CHECKOUT_EXPIRE_IN_SECONDS",
        ),
    )

    whatsapp_provider: str = "console"
    whatsapp_allowed_plan_codes: list[str] | str = ["investisseur", "pro"]
    whatsapp_verification_code_ttl_minutes: int = 10
    whatsapp_verification_max_attempts: int = 5
    whatsapp_console_expose_code: bool | None = None
    whatsapp_twilio_account_sid: str | None = None
    whatsapp_twilio_auth_token: SecretStr | None = None
    whatsapp_twilio_from_number: str | None = None
    whatsapp_twilio_status_callback_url: str | None = None
    whatsapp_twilio_validate_signature: bool = True

    supabase_url: str | None = None
    supabase_anon_key: SecretStr | None = None

    llm_budget_default_usd: float = 0.10
    llm_budget_report_standard_usd: float = 0.12
    llm_budget_report_premium_usd: float = 0.50
    llm_budget_route_short_usd: float = 0.03
    llm_budget_research_web_usd: float = 0.20
    llm_budget_extract_fast_usd: float = 0.04
    llm_budget_long_context_usd: float = 0.30

    openai_compat_base_url: str | None = None
    openai_compat_api_key: SecretStr | None = None
    openai_compat_min_output_tokens: int = 16
    openai_compat_timeout_seconds: int = 60
    local_embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    local_embedding_backend: str = Field(
        default="auto",
        validation_alias=AliasChoices(
            "local_embedding_backend",
            "LOCAL_EMBEDDING_BACKEND",
            "LOCAL_EMBEDDING_MODE",
        ),
    )

    anthropic_api_key: SecretStr | None = None
    google_api_key: SecretStr | None = None

    default_market_timezone: str | None = None
    brvm_session_open: str | None = None
    brvm_session_close: str | None = None
    market_schedule_path: str = str(DEFAULT_SCHEDULE_PATH)
    external_configuration_path: str = str(DEFAULT_EXTERNAL_CONFIGURATION_PATH)

    model_config = SettingsConfigDict(
        env_file=str(DEFAULT_ENV_FILE),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @model_validator(mode="after")
    def hydrate_missing_values(self) -> "Settings":
        external_config = _parse_external_configuration(Path(self.external_configuration_path))

        self.runtime_role = self.runtime_role.strip().lower()
        self.app_env = self.app_env.strip().lower()
        self.cors_allowed_origins = _normalize_string_list(self.cors_allowed_origins)
        self.app_default_plan_code = self.app_default_plan_code.strip().lower()
        self.app_session_cookie_samesite = self.app_session_cookie_samesite.strip().lower()
        self.auth_admin_emails = [item.lower() for item in _normalize_string_list(self.auth_admin_emails)]
        self.auth_trusted_origins = [
            origin for origin in (_normalize_origin(item) for item in _normalize_string_list(self.auth_trusted_origins)) if origin
        ]
        self.billing_default_currency_iso = (self.billing_default_currency_iso or "XOF").strip().upper() or "XOF"
        self.fedapay_environment = self.fedapay_environment.strip().lower()
        self.whatsapp_provider = self.whatsapp_provider.strip().lower()
        self.local_embedding_backend = self.local_embedding_backend.strip().lower()
        self.whatsapp_allowed_plan_codes = [item.lower() for item in _normalize_string_list(self.whatsapp_allowed_plan_codes)]
        if self.app_session_cookie_secure is None:
            self.app_session_cookie_secure = self.app_env not in LOCAL_ENVIRONMENTS
        if self.whatsapp_console_expose_code is None:
            self.whatsapp_console_expose_code = self.app_env in LOCAL_ENVIRONMENTS

        if not self.service_api_secret or self.service_api_secret == "change-me-service":
            legacy_admin_secret = self.admin_api_secret.strip()
            if legacy_admin_secret and legacy_admin_secret != "brvm-admin":
                self.service_api_secret = legacy_admin_secret

        if not self.openai_compat_base_url:
            self.openai_compat_base_url = external_config.get("base_url")
        if not self.openai_compat_api_key and external_config.get("api_key"):
            self.openai_compat_api_key = SecretStr(external_config["api_key"])

        if self.openai_compat_base_url:
            self.openai_compat_base_url = self.openai_compat_base_url.rstrip("/")
        if self.supabase_url:
            self.supabase_url = self.supabase_url.rstrip("/")
        if self.auth_password_reset_redirect_url:
            self.auth_password_reset_redirect_url = self.auth_password_reset_redirect_url.rstrip("/")
        if self.app_public_base_url:
            self.app_public_base_url = self.app_public_base_url.rstrip("/")
        if self.fedapay_api_base_url:
            self.fedapay_api_base_url = self.fedapay_api_base_url.rstrip("/")
        if self.app_session_cookie_domain:
            self.app_session_cookie_domain = self.app_session_cookie_domain.strip() or None
        if self.feexpay_shop_id:
            self.feexpay_shop_id = self.feexpay_shop_id.strip() or None
        self.feexpay_payment_range = self.feexpay_payment_range.strip().upper() or "ALL"
        self.feexpay_payment_method = self.feexpay_payment_method.strip().upper() or "ALL"
        if self.feexpay_checkout_expire_in_seconds <= 0:
            self.feexpay_checkout_expire_in_seconds = 86400
        if self.whatsapp_twilio_status_callback_url:
            self.whatsapp_twilio_status_callback_url = self.whatsapp_twilio_status_callback_url.rstrip("/")

        if self.runtime_role not in VALID_RUNTIME_ROLES:
            raise ValueError("RUNTIME_ROLE must be one of: auto, web, worker")
        self.runtime_role = _detect_runtime_role(self.runtime_role)

        if self.fedapay_environment not in VALID_FEEXPAY_ENVIRONMENTS:
            raise ValueError("FEEXPAY_ENVIRONMENT must be one of: sandbox, live")
        if not self.fedapay_api_base_url:
            self.fedapay_api_base_url = DEFAULT_FEEXPAY_API_BASE_URL
        if self.feexpay_payment_method not in VALID_FEEXPAY_PAYMENT_METHODS:
            raise ValueError("FEEXPAY_PAYMENT_METHOD must be one of: MOBILE, CARD, ALL")
        if self.local_embedding_backend not in {"auto", "hash", "native"}:
            raise ValueError("LOCAL_EMBEDDING_BACKEND must be one of: auto, hash, native")
        if self.local_embedding_backend == "auto" and self.app_env in LOCAL_ENVIRONMENTS:
            self.local_embedding_backend = "hash"

        if self.app_session_cookie_samesite not in VALID_COOKIE_SAMESITE:
            raise ValueError("APP_SESSION_COOKIE_SAMESITE must be one of: lax, strict, none")
        if self.app_session_cookie_samesite == "none" and not self.app_session_cookie_secure:
            raise ValueError("APP_SESSION_COOKIE_SAMESITE=none requires APP_SESSION_COOKIE_SECURE=true")

        database_source_url = self.database_url
        alembic_source_url = self.alembic_database_url
        database_uses_default = self.database_url == DEFAULT_DATABASE_URL
        alembic_uses_default = not alembic_source_url or alembic_source_url == DEFAULT_ALEMBIC_DATABASE_URL

        if self.supabase_database_url and database_uses_default:
            database_source_url = self.supabase_database_url
            self.database_url = self.supabase_database_url

        if self.supabase_direct_url and alembic_uses_default:
            alembic_source_url = self.supabase_direct_url
            self.alembic_database_url = self.supabase_direct_url
        elif self.supabase_database_url and database_uses_default and alembic_uses_default:
            alembic_source_url = self.supabase_database_url
            self.alembic_database_url = self.supabase_database_url

        self.database_url = _normalize_database_url(database_source_url, async_mode=True)

        if alembic_source_url:
            self.alembic_database_url = _normalize_database_url(alembic_source_url, async_mode=False)
        else:
            self.alembic_database_url = _normalize_database_url(database_source_url, async_mode=False)

        schedule = _load_market_schedule(Path(self.market_schedule_path))
        if not self.default_market_timezone:
            self.default_market_timezone = str(schedule["timezone"])
        if not self.brvm_session_open:
            self.brvm_session_open = str(schedule["default_session"]["open"])
        if not self.brvm_session_close:
            self.brvm_session_close = str(schedule["default_session"]["close"])

        if not self.auth_trusted_origins:
            derived_origins = []
            if self.app_public_base_url:
                origin = _normalize_origin(self.app_public_base_url)
                if origin:
                    derived_origins.append(origin)
            derived_origins.extend(
                origin for origin in (_normalize_origin(item) for item in self.cors_allowed_origins) if origin
            )
            self.auth_trusted_origins = list(dict.fromkeys(derived_origins))

        requires_public_runtime = self.runtime_role in {"auto", "web"}

        if self.app_env not in LOCAL_ENVIRONMENTS and requires_public_runtime:
            missing_settings: list[str] = []
            if _is_placeholder_secret(self.service_api_secret):
                missing_settings.append("SERVICE_API_SECRET")
            if not self.supabase_url:
                missing_settings.append("SUPABASE_URL")
            if not self.supabase_anon_key_value:
                missing_settings.append("SUPABASE_ANON_KEY")
            if not self.app_public_base_url:
                missing_settings.append("APP_PUBLIC_BASE_URL")
            if not self.auth_password_reset_redirect_url:
                missing_settings.append("AUTH_PASSWORD_RESET_REDIRECT_URL")
            if not self.feexpay_api_key_value:
                missing_settings.append("FEEXPAY_API_KEY")
            if not self.feexpay_webhook_secret_value:
                missing_settings.append("FEEXPAY_WEBHOOK_SECRET")
            if not self.feexpay_shop_id_value:
                missing_settings.append("FEEXPAY_SHOP_ID")
            if not self.cors_allowed_origins:
                missing_settings.append("CORS_ALLOWED_ORIGINS")
            if not self.auth_trusted_origins:
                missing_settings.append("AUTH_TRUSTED_ORIGINS")
            if not self.app_session_cookie_secure:
                raise ValueError("APP_SESSION_COOKIE_SECURE must be true outside local environments")
            if missing_settings:
                raise ValueError(
                    "Missing required settings for non-local environment: " + ", ".join(sorted(missing_settings))
                )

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

    @property
    def supabase_anon_key_value(self) -> str | None:
        if not self.supabase_anon_key:
            return None
        return self.supabase_anon_key.get_secret_value()

    @property
    def whatsapp_twilio_auth_token_value(self) -> str | None:
        if not self.whatsapp_twilio_auth_token:
            return None
        return self.whatsapp_twilio_auth_token.get_secret_value()

    @property
    def fedapay_secret_key_value(self) -> str | None:
        if not self.fedapay_secret_key:
            return None
        return self.fedapay_secret_key.get_secret_value()

    @property
    def feexpay_api_key_value(self) -> str | None:
        return self.fedapay_secret_key_value

    @property
    def fedapay_webhook_secret_value(self) -> str | None:
        if not self.fedapay_webhook_secret:
            return None
        return self.fedapay_webhook_secret.get_secret_value()

    @property
    def feexpay_webhook_secret_value(self) -> str | None:
        return self.fedapay_webhook_secret_value

    @property
    def feexpay_api_base_url_value(self) -> str:
        return self.fedapay_api_base_url or DEFAULT_FEEXPAY_API_BASE_URL

    @property
    def feexpay_shop_id_value(self) -> str | None:
        if not self.feexpay_shop_id:
            return None
        return self.feexpay_shop_id.strip() or None

    @property
    def feexpay_payment_range_value(self) -> str:
        return self.feexpay_payment_range.strip().upper() or "ALL"

    @property
    def feexpay_payment_method_value(self) -> str:
        return self.feexpay_payment_method.strip().upper() or "ALL"

    @property
    def feexpay_checkout_expire_in_seconds_value(self) -> int:
        return max(int(self.feexpay_checkout_expire_in_seconds), 60)

    def provider_state(self) -> dict[str, bool]:
        return {
            "openai_compat": bool(self.openai_compat_base_url and self.openai_compat_api_key_value),
            "anthropic": bool(self.anthropic_api_key_value),
            "google": bool(self.google_api_key_value),
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


@lru_cache(maxsize=1)
def get_worker_settings() -> Settings:
    return Settings(runtime_role="worker")
