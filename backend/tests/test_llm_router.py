from __future__ import annotations

import pytest

from app.core.config import Settings
from app.core.exceptions import RoutingError
from app.llm.clients.openai_compat import OpenAICompatClient
from app.llm.registry import build_default_registry
from app.llm.router import LLMRouter


def _configured_settings() -> Settings:
    return Settings(
        openai_compat_base_url="https://example.com/v1",
        openai_compat_api_key="sk-test",
        external_configuration_path="/tmp/does-not-exist.txt",
    )


def test_router_selects_primary_model_when_available():
    settings = _configured_settings()
    registry = build_default_registry(settings)
    router = LLMRouter(settings=settings, registry=registry)

    selected = router.select_model("coding_default")
    assert selected.model_id == "gpt-5.3-codex"


def test_router_uses_fallback_chain():
    settings = _configured_settings()
    registry = build_default_registry(settings)
    router = LLMRouter(settings=settings, registry=registry)

    selected = router.select_model("coding_default", excluded_models={"gpt-5.3-codex"})
    assert selected.model_id == "gpt-5.4"


def test_router_raises_when_no_provider_configured():
    settings = Settings(
        openai_compat_base_url=None,
        openai_compat_api_key=None,
        anthropic_api_key=None,
        google_api_key=None,
        external_configuration_path="/tmp/does-not-exist.txt",
    )
    registry = build_default_registry(settings)
    router = LLMRouter(settings=settings, registry=registry)

    with pytest.raises(RoutingError):
        router.select_model("report_standard")


def test_openai_compat_client_enforces_minimum_output_tokens():
    client = OpenAICompatClient(
        base_url="https://example.com/v1",
        api_key="sk-test",
        min_output_tokens=16,
    )

    payload = client.build_payload(
        model="gpt-5.4-mini",
        messages=[{"role": "user", "content": "hello"}],
        max_tokens=4,
    )

    assert payload["max_tokens"] == 16
