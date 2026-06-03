from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.core.config import Settings
from app.core.exceptions import ExternalAPIError
from app.llm.factory import build_default_provider_factory
from app.llm.providers import AnthropicProvider, GoogleProvider
from app.llm.router import build_default_router
from app.llm.types import ModelSpec
from app.orchestrator.service import AnalysisOrchestrator
from app.realtime.explainer import RealtimeExplainer
from app.realtime.types import RealtimeEventPayload
from app.sentiment.pipeline import SentimentPipeline
from app.sentiment.types import NewsItem


class _FakeResponse:
    def __init__(self, payload: dict, status_code: int = 200) -> None:
        self._payload = payload
        self.status_code = status_code
        self.text = str(payload)

    def json(self) -> dict:
        return self._payload


class _FakeAsyncClient:
    calls: list[dict[str, object]] = []
    response_payload: dict[str, object] = {}
    response_status: int = 200
    instances = 0

    def __init__(self, *args, **kwargs) -> None:  # noqa: ANN002, ANN003
        type(self).instances += 1
        self.init_kwargs = kwargs

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb) -> bool:  # noqa: ANN001
        return False

    async def post(self, url: str, headers=None, json=None, params=None):  # noqa: ANN001
        type(self).calls.append(
            {
                "url": url,
                "headers": dict(headers or {}),
                "json": json,
                "params": dict(params or {}),
            }
        )
        return _FakeResponse(type(self).response_payload, type(self).response_status)


def _test_settings(**overrides) -> Settings:
    base = {
        "app_env": "test",
        "external_configuration_path": "/tmp/does-not-exist.txt",
        "market_schedule_path": "/tmp/does-not-exist.json",
    }
    base.update(overrides)
    return Settings(**base)


@pytest.mark.asyncio
async def test_anthropic_provider_builds_payload_and_normalizes_response(monkeypatch) -> None:
    _FakeAsyncClient.calls.clear()
    _FakeAsyncClient.instances = 0
    _FakeAsyncClient.response_status = 200
    _FakeAsyncClient.response_payload = {
        "id": "msg_123",
        "stop_reason": "end_turn",
        "content": [{"type": "text", "text": "Réponse anthropique"}],
        "usage": {"input_tokens": 12, "output_tokens": 34},
    }
    monkeypatch.setattr("app.llm.providers.anthropic.httpx.AsyncClient", _FakeAsyncClient)

    provider = AnthropicProvider(api_key="sk-anthropic", min_output_tokens=32)
    response = await provider.chat_completions(
        model="claude-sonnet-4-6",
        messages=[
            {"role": "system", "content": "Contexte système"},
            {"role": "user", "content": "Bonjour"},
        ],
        max_tokens=8,
        temperature=0.1,
    )

    assert response["provider"] == "anthropic"
    assert response["choices"][0]["message"]["content"] == "Réponse anthropique"
    assert response["usage"]["prompt_tokens"] == 12
    assert response["usage"]["completion_tokens"] == 34
    assert len(_FakeAsyncClient.calls) == 1
    call = _FakeAsyncClient.calls[0]
    assert call["url"].endswith("/messages")
    assert call["headers"]["x-api-key"] == "sk-anthropic"
    assert call["headers"]["anthropic-version"] == "2023-06-01"
    assert call["json"]["max_tokens"] == 32
    assert call["json"]["system"] == "Contexte système"


@pytest.mark.asyncio
async def test_google_provider_builds_payload_and_normalizes_response(monkeypatch) -> None:
    _FakeAsyncClient.calls.clear()
    _FakeAsyncClient.instances = 0
    _FakeAsyncClient.response_status = 200
    _FakeAsyncClient.response_payload = {
        "responseId": "gemini_123",
        "candidates": [
            {
                "content": {"parts": [{"text": "Réponse Gemini"}]},
                "finishReason": "STOP",
            }
        ],
        "usageMetadata": {"promptTokenCount": 7, "candidatesTokenCount": 9},
    }
    monkeypatch.setattr("app.llm.providers.google.httpx.AsyncClient", _FakeAsyncClient)

    provider = GoogleProvider(api_key="sk-google", min_output_tokens=24)
    response = await provider.chat_completions(
        model="gemini-2.5-pro",
        messages=[
            {"role": "system", "content": "Contexte système"},
            {"role": "user", "content": "Bonjour"},
        ],
        max_tokens=8,
        temperature=0.1,
    )

    assert response["provider"] == "google"
    assert response["choices"][0]["message"]["content"] == "Réponse Gemini"
    assert response["usage"]["prompt_tokens"] == 7
    assert response["usage"]["completion_tokens"] == 9
    assert len(_FakeAsyncClient.calls) == 1
    call = _FakeAsyncClient.calls[0]
    assert call["url"].endswith("/models/gemini-2.5-pro:generateContent")
    assert call["params"]["key"] == "sk-google"
    assert call["json"]["generationConfig"]["maxOutputTokens"] == 24
    assert call["json"]["systemInstruction"]["parts"][0]["text"] == "Contexte système"


def test_router_exposes_anthropic_and_google_fallbacks_when_configured() -> None:
    settings = _test_settings(
        openai_compat_base_url=None,
        openai_compat_api_key=None,
        anthropic_api_key="anthropic-key",
        google_api_key="google-key",
    )
    router = build_default_router(settings)

    chain = router.fallback_chain("report_standard")

    assert [model.model_id for model in chain] == ["claude-sonnet-4-6", "gemini-2.5-pro"]
    assert [model.provider for model in chain] == ["anthropic", "google"]


class _FakeProviderFactory:
    def __init__(self) -> None:
        self.calls: list[ModelSpec] = []

    async def chat_completions(self, *, model: ModelSpec, messages, max_tokens=None, temperature=None, extra=None, verify_ssl=None):  # noqa: ANN001
        self.calls.append(model)
        if model.provider == "openai_compat":
            raise ExternalAPIError("openai down")
        return {
            "choices": [{"message": {"content": "{\"relevance_label\":\"relevant\",\"sentiment_label\":\"positive\"}"}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5},
        }


class _FakeRouter:
    def fallback_chain(self, profile: str, excluded_models: set[str] | None = None):  # noqa: ARG002
        return [
            ModelSpec(model_id="gpt-5.4", provider="openai_compat"),
            ModelSpec(model_id="claude-sonnet-4-6", provider="anthropic"),
            ModelSpec(model_id="gemini-2.5-pro", provider="google"),
        ]


@pytest.mark.asyncio
async def test_orchestrator_falls_back_from_openai_to_anthropic() -> None:
    orchestrator = AnalysisOrchestrator(router=_FakeRouter(), provider_factory=_FakeProviderFactory())

    result, attempts, fallback_count = await orchestrator._run_llm_with_fallback(
        profile="report_standard",
        user_prompt="Bonjour",
    )

    assert attempts == 2
    assert fallback_count == 1
    assert result.model.provider == "anthropic"
    assert result.content.startswith("{")


class _FakeRealtimeRouter:
    def select_model(self, profile: str):  # noqa: ARG002
        return ModelSpec(model_id="claude-sonnet-4-6", provider="anthropic")


class _FakeRealtimeProviderFactory:
    def __init__(self) -> None:
        self.calls: list[ModelSpec] = []

    async def chat_completions(self, *, model: ModelSpec, messages, max_tokens=None, temperature=None, extra=None, verify_ssl=None):  # noqa: ANN001
        self.calls.append(model)
        return {
            "choices": [{"message": {"content": "Explication courte"}}],
            "usage": {"prompt_tokens": 4, "completion_tokens": 6},
        }


@pytest.mark.asyncio
async def test_realtime_explainer_uses_multi_provider_factory(monkeypatch) -> None:
    fake_factory = _FakeRealtimeProviderFactory()
    monkeypatch.setattr("app.realtime.explainer.build_default_router", lambda: _FakeRealtimeRouter())
    monkeypatch.setattr("app.realtime.explainer.build_default_provider_factory", lambda: fake_factory)

    explainer = RealtimeExplainer()
    explanation, status = await explainer.explain(
        RealtimeEventPayload(
            event_type="breakout",
            severity="warn",
            company_symbol="SNTS",
            timestamp=datetime.now(timezone.utc),
            message="SNTS monte sur la séance",
            context={"change_pct": 5.2},
        )
    )

    assert status == "ok"
    assert explanation == "Explication courte"
    assert len(fake_factory.calls) == 1
    assert fake_factory.calls[0].provider == "anthropic"


class _FakeSentimentRouter:
    def fallback_chain(self, profile: str, excluded_models: set[str] | None = None):  # noqa: ARG002
        return [ModelSpec(model_id="claude-haiku-4-5", provider="anthropic")]


class _FakeSentimentProviderFactory:
    def __init__(self) -> None:
        self.calls: list[ModelSpec] = []

    async def chat_completions(self, *, model: ModelSpec, messages, max_tokens=None, temperature=None, extra=None, verify_ssl=None):  # noqa: ANN001
        self.calls.append(model)
        return {
            "choices": [{"message": {"content": '{"relevance_label":"relevant","sentiment_label":"positive"}'}}],
            "usage": {"prompt_tokens": 4, "completion_tokens": 6},
        }


@pytest.mark.asyncio
async def test_sentiment_pipeline_refines_ambiguous_items_via_provider_factory(monkeypatch, sqlite_async_session_factory) -> None:
    from app.db.base import Base

    engine = sqlite_async_session_factory.kw["bind"]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    fake_factory = _FakeSentimentProviderFactory()
    monkeypatch.setattr("app.sentiment.pipeline.build_default_router", lambda: _FakeSentimentRouter())
    monkeypatch.setattr("app.sentiment.pipeline.build_default_provider_factory", lambda: fake_factory)

    pipeline = SentimentPipeline()
    item = NewsItem(
        title="Annonce BRVM",
        body_text="Message neutre sans signal fort",
        source_url="https://example.com/a",
        source_domain="example.com",
        company_symbol="SNTS",
        published_at=datetime.now(timezone.utc),
        source_confidence=0.7,
    )

    async with sqlite_async_session_factory() as session:
        result = await pipeline.process_news(session, items=[item], batch_id="batch-001")

    assert result["deduplicated_items"] == 1
    assert result["records_written"] == 1
    assert result["snapshots_written"] == 2
    assert len(fake_factory.calls) == 1
    assert fake_factory.calls[0].provider == "anthropic"
