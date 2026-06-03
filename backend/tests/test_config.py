from __future__ import annotations

from pathlib import Path

import pytest

from app.core.config import DEFAULT_DATABASE_URL, Settings


def test_configuration_txt_fallback(tmp_path: Path):
    external = tmp_path / "Configuration.txt"
    external.write_text(
        'base_url="https://build.lewisnote.com/v1\n'
        'api_key="sk-local-test-key"\n',
        encoding="utf-8",
    )

    settings = Settings(
        openai_compat_base_url=None,
        openai_compat_api_key=None,
        external_configuration_path=str(external),
        market_schedule_path=str(tmp_path / "missing_market_calendar.json"),
    )

    assert settings.openai_compat_base_url == "https://build.lewisnote.com/v1"
    assert settings.openai_compat_api_key_value == "sk-local-test-key"
    assert settings.brvm_session_open == "09:00"
    assert settings.brvm_session_close == "15:30"


def test_supabase_urls_override_default_database_settings(tmp_path: Path):
    settings = Settings(
        database_url=DEFAULT_DATABASE_URL,
        alembic_database_url=None,
        supabase_database_url='postgresql://postgres.project:pwd@aws-0-eu-west-3.pooler.supabase.com:6543/postgres?sslmode=require',
        supabase_direct_url='postgresql://postgres:pwd@db.project.supabase.co:5432/postgres?sslmode=require',
        external_configuration_path=str(tmp_path / "missing_Configuration.txt"),
        market_schedule_path=str(tmp_path / "missing_market_calendar.json"),
    )

    assert settings.database_url == 'postgresql+asyncpg://postgres.project:pwd@aws-0-eu-west-3.pooler.supabase.com:6543/postgres?ssl=require'
    assert settings.alembic_database_url == 'postgresql+psycopg://postgres:pwd@db.project.supabase.co:5432/postgres?sslmode=require'


def test_supabase_direct_url_overrides_default_alembic_setting(tmp_path: Path):
    settings = Settings(
        database_url=DEFAULT_DATABASE_URL,
        alembic_database_url='postgresql+psycopg://brvm:brvm@postgres:5432/brvm',
        supabase_database_url='postgresql://postgres.project:pwd@aws-0-eu-west-3.pooler.supabase.com:6543/postgres?sslmode=require',
        supabase_direct_url='postgresql://postgres:pwd@db.project.supabase.co:5432/postgres?sslmode=require',
        external_configuration_path=str(tmp_path / "missing_Configuration.txt"),
        market_schedule_path=str(tmp_path / "missing_market_calendar.json"),
    )

    assert settings.database_url == 'postgresql+asyncpg://postgres.project:pwd@aws-0-eu-west-3.pooler.supabase.com:6543/postgres?ssl=require'
    assert settings.alembic_database_url == 'postgresql+psycopg://postgres:pwd@db.project.supabase.co:5432/postgres?sslmode=require'


def test_generic_postgresql_urls_are_normalized_for_sqlalchemy(tmp_path: Path):
    settings = Settings(
        database_url='postgresql://user:pwd@db.example.com:5432/brvm?sslmode=require',
        alembic_database_url=None,
        supabase_database_url=None,
        supabase_direct_url=None,
        external_configuration_path=str(tmp_path / "missing_Configuration.txt"),
        market_schedule_path=str(tmp_path / "missing_market_calendar.json"),
    )

    assert settings.database_url == 'postgresql+asyncpg://user:pwd@db.example.com:5432/brvm?ssl=require'
    assert settings.alembic_database_url == 'postgresql+psycopg://user:pwd@db.example.com:5432/brvm?sslmode=require'


def test_whatsapp_defaults_are_normalized(tmp_path: Path):
    settings = Settings(
        whatsapp_provider=' TWILIO ',
        whatsapp_allowed_plan_codes='Investisseur, Pro',
        external_configuration_path=str(tmp_path / 'missing_Configuration.txt'),
        market_schedule_path=str(tmp_path / 'missing_market_calendar.json'),
    )

    assert settings.app_default_plan_code == 'standard'
    assert settings.whatsapp_provider == 'twilio'
    assert settings.whatsapp_allowed_plan_codes == ['investisseur', 'pro']


def test_service_secret_can_fallback_to_legacy_admin_secret_in_non_local_env(tmp_path: Path):
    settings = Settings(
        app_env='staging',
        service_api_secret='change-me-service',
        admin_api_secret='legacy-shared-secret',
        supabase_url='https://project-ref.supabase.co',
        supabase_anon_key='anon-key',
        app_public_base_url='https://app.example.com',
        auth_password_reset_redirect_url='https://app.example.com/connexion',
        cors_allowed_origins='https://app.example.com',
        auth_trusted_origins='',
        fedapay_secret_key='fedapay-secret',
        fedapay_webhook_secret='fedapay-webhook-secret',
        feexpay_shop_id='shop-test-001',
        app_session_cookie_secure=True,
        external_configuration_path=str(tmp_path / 'missing_Configuration.txt'),
        market_schedule_path=str(tmp_path / 'missing_market_calendar.json'),
    )

    assert settings.service_api_secret == 'legacy-shared-secret'
    assert settings.auth_trusted_origins == ['https://app.example.com']




def test_local_embedding_backend_can_be_forced_to_hash(tmp_path: Path):
    settings = Settings(
        local_embedding_backend='hash',
        external_configuration_path=str(tmp_path / 'missing_Configuration.txt'),
        market_schedule_path=str(tmp_path / 'missing_market_calendar.json'),
    )

    assert settings.local_embedding_backend == 'hash'


def test_cookie_samesite_none_requires_secure(tmp_path: Path):
    with pytest.raises(ValueError, match='APP_SESSION_COOKIE_SAMESITE=none requires APP_SESSION_COOKIE_SECURE=true'):
        Settings(
            app_env='test',
            app_session_cookie_secure=False,
            app_session_cookie_samesite='none',
            external_configuration_path=str(tmp_path / 'missing_Configuration.txt'),
            market_schedule_path=str(tmp_path / 'missing_market_calendar.json'),
        )


def test_non_local_environment_requires_auth_configuration(tmp_path: Path):
    with pytest.raises(ValueError, match='Missing required settings for non-local environment'):
        Settings(
            app_env='production',
            service_api_secret='change-me-service',
            app_session_cookie_secure=True,
            external_configuration_path=str(tmp_path / 'missing_Configuration.txt'),
            market_schedule_path=str(tmp_path / 'missing_market_calendar.json'),
        )


def test_worker_runtime_skips_public_auth_requirements_in_non_local_env(tmp_path: Path):
    settings = Settings(
        app_env='production',
        runtime_role='worker',
        database_url=DEFAULT_DATABASE_URL,
        supabase_database_url='postgresql://postgres.project:pwd@aws-0-eu-west-3.pooler.supabase.com:6543/postgres?sslmode=require',
        external_configuration_path=str(tmp_path / 'missing_Configuration.txt'),
        market_schedule_path=str(tmp_path / 'missing_market_calendar.json'),
    )

    assert settings.runtime_role == 'worker'
    assert settings.database_url == 'postgresql+asyncpg://postgres.project:pwd@aws-0-eu-west-3.pooler.supabase.com:6543/postgres?ssl=require'


def test_auto_runtime_detects_repo_scripts_as_worker(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr('sys.argv', ['scripts/report_data_coverage.py'])

    settings = Settings(
        app_env='production',
        runtime_role='auto',
        database_url=DEFAULT_DATABASE_URL,
        supabase_database_url='postgresql://postgres.project:pwd@aws-0-eu-west-3.pooler.supabase.com:6543/postgres?sslmode=require',
        external_configuration_path=str(tmp_path / 'missing_Configuration.txt'),
        market_schedule_path=str(tmp_path / 'missing_market_calendar.json'),
    )

    assert settings.runtime_role == 'worker'
