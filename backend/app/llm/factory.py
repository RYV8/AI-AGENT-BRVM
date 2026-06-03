from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from app.core.config import Settings, get_settings
from app.core.exceptions import ProviderNotConfiguredError
from app.llm.clients.openai_compat import OpenAICompatClient
from app.llm.providers import AnthropicProvider, GoogleProvider
from app.llm.types import ModelSpec


class LLMProviderFactory:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._clients: dict[str, Any] = {}

    def _provider_client(self, provider: str) -> Any:
        if provider in self._clients:
            return self._clients[provider]

        if provider == "openai_compat":
            client = OpenAICompatClient.from_settings(self.settings)
        elif provider == "anthropic":
            client = AnthropicProvider.from_settings(self.settings)
        elif provider == "google":
            client = GoogleProvider.from_settings(self.settings)
        else:
            raise ProviderNotConfiguredError(f"Unsupported LLM provider: {provider}")

        self._clients[provider] = client
        return client

    async def chat_completions(
        self,
        *,
        model: ModelSpec,
        messages: Sequence[Mapping[str, Any]],
        max_tokens: int | None = None,
        temperature: float | None = 0.2,
        extra: Mapping[str, Any] | None = None,
        verify_ssl: bool | None = None,
    ) -> dict[str, Any]:
        client = self._provider_client(model.provider)
        return await client.chat_completions(
            model=model.model_id,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            extra=extra,
            verify_ssl=verify_ssl,
        )


def build_default_provider_factory(settings: Settings | None = None) -> LLMProviderFactory:
    return LLMProviderFactory(settings=settings or get_settings())
