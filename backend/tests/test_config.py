from __future__ import annotations

from pathlib import Path

from app.core.config import Settings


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
