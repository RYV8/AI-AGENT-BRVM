from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import httpx

from app.core.config import Settings, get_settings
from app.core.exceptions import ExternalAPIError, ProviderNotConfiguredError
from app.llm.providers._shared import _extract_text, build_openai_like_response, split_system_messages


class AnthropicProvider:
    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = "https://api.anthropic.com/v1",
        timeout_seconds: int = 60,
        min_output_tokens: int = 16,
        api_version: str = "2023-06-01",
        verify_ssl: bool = True,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.min_output_tokens = max(min_output_tokens, 1)
        self.api_version = api_version
        self.verify_ssl = verify_ssl

    @classmethod
    def from_settings(cls, settings: Settings | None = None) -> "AnthropicProvider":
        resolved = settings or get_settings()
        if not resolved.anthropic_api_key_value:
            raise ProviderNotConfiguredError("ANTHROPIC_API_KEY is not configured")

        return cls(
            api_key=resolved.anthropic_api_key_value,
            timeout_seconds=resolved.openai_compat_timeout_seconds,
            min_output_tokens=resolved.openai_compat_min_output_tokens,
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
        system_text, normalized_messages = split_system_messages(messages)
        requested_max_tokens = max_tokens or self.min_output_tokens
        payload: dict[str, Any] = {
            "model": model,
            "max_tokens": max(requested_max_tokens, self.min_output_tokens),
            "messages": normalized_messages,
        }
        if system_text:
            payload["system"] = system_text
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
            "x-api-key": self.api_key,
            "anthropic-version": self.api_version,
            "content-type": "application/json",
        }
        url = f"{self.base_url}/messages"

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout_seconds,
                verify=self.verify_ssl if verify_ssl is None else verify_ssl,
            ) as client:
                response = await client.post(url=url, headers=headers, json=payload)
        except httpx.HTTPError as exc:
            raise ExternalAPIError(f"Anthropic request failed: {exc}") from exc

        if response.status_code >= 400:
            raise ExternalAPIError(f"Anthropic request failed with status {response.status_code}: {response.text}")

        try:
            data = response.json()
        except ValueError as exc:
            raise ExternalAPIError("Anthropic response was not valid JSON") from exc

        if not isinstance(data, dict):
            raise ExternalAPIError("Anthropic response must be a JSON object")

        text = _extract_text(data.get("content"))
        if not text:
            raise ExternalAPIError("Anthropic response missing assistant content")

        usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}
        input_tokens = usage.get("input_tokens") if isinstance(usage, dict) else None
        output_tokens = usage.get("output_tokens") if isinstance(usage, dict) else None

        return build_openai_like_response(
            provider="anthropic",
            model=model,
            text=text,
            input_tokens=int(input_tokens) if isinstance(input_tokens, int) else None,
            output_tokens=int(output_tokens) if isinstance(output_tokens, int) else None,
            raw_id=str(data.get("id") or "") or None,
            finish_reason=str(data.get("stop_reason") or "stop"),
            extra={"provider_raw": data},
        )
