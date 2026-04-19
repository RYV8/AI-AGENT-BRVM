from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import httpx

from app.core.config import Settings, get_settings
from app.core.exceptions import ExternalAPIError, ProviderNotConfiguredError


class OpenAICompatClient:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        timeout_seconds: int = 60,
        min_output_tokens: int = 16,
        verify_ssl: bool = True,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout_seconds = timeout_seconds
        self.min_output_tokens = max(min_output_tokens, 1)
        self.verify_ssl = verify_ssl

    @classmethod
    def from_settings(cls, settings: Settings | None = None) -> "OpenAICompatClient":
        resolved = settings or get_settings()
        if not resolved.openai_compat_base_url or not resolved.openai_compat_api_key_value:
            raise ProviderNotConfiguredError("OPENAI_COMPAT_BASE_URL and OPENAI_COMPAT_API_KEY are required")

        return cls(
            base_url=resolved.openai_compat_base_url,
            api_key=resolved.openai_compat_api_key_value,
            timeout_seconds=resolved.openai_compat_timeout_seconds,
            min_output_tokens=resolved.openai_compat_min_output_tokens,
            verify_ssl=True,
        )

    def build_payload(
        self,
        *,
        model: str,
        messages: Sequence[Mapping[str, Any]],
        max_tokens: int | None = None,
        temperature: float | None = 0.2,
        extra: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        requested_max_tokens = max_tokens or self.min_output_tokens
        payload: dict[str, Any] = {
            "model": model,
            "messages": list(messages),
            "max_tokens": max(requested_max_tokens, self.min_output_tokens),
        }
        if temperature is not None:
            payload["temperature"] = temperature
        if extra:
            payload.update(dict(extra))
        return payload

    async def chat_completions(
        self,
        *,
        model: str,
        messages: Sequence[Mapping[str, Any]],
        max_tokens: int | None = None,
        temperature: float | None = 0.2,
        extra: Mapping[str, Any] | None = None,
        verify_ssl: bool | None = None,
    ) -> dict[str, Any]:
        payload = self.build_payload(
            model=model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            extra=extra,
        )
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        url = f"{self.base_url}/chat/completions"

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout_seconds,
                verify=self.verify_ssl if verify_ssl is None else verify_ssl,
            ) as client:
                response = await client.post(url=url, headers=headers, json=payload)
        except httpx.HTTPError as exc:
            raise ExternalAPIError(f"OpenAI-compatible request failed: {exc}") from exc

        if response.status_code >= 400:
            raise ExternalAPIError(
                f"OpenAI-compatible request failed with status {response.status_code}: {response.text}"
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise ExternalAPIError("OpenAI-compatible response was not valid JSON") from exc

        if "choices" not in data:
            raise ExternalAPIError("OpenAI-compatible response missing 'choices'")

        return data
