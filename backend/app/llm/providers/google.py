from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import httpx

from app.core.config import Settings, get_settings
from app.core.exceptions import ExternalAPIError, ProviderNotConfiguredError
from app.llm.providers._shared import _extract_text, build_openai_like_response, split_system_messages


class GoogleProvider:
    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = "https://generativelanguage.googleapis.com/v1beta",
        timeout_seconds: int = 60,
        min_output_tokens: int = 16,
        verify_ssl: bool = True,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.min_output_tokens = max(min_output_tokens, 1)
        self.verify_ssl = verify_ssl

    @classmethod
    def from_settings(cls, settings: Settings | None = None) -> "GoogleProvider":
        resolved = settings or get_settings()
        if not resolved.google_api_key_value:
            raise ProviderNotConfiguredError("GOOGLE_API_KEY is not configured")

        return cls(
            api_key=resolved.google_api_key_value,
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
            "contents": [
                {
                    "role": "model" if item["role"] == "assistant" else "user",
                    "parts": [{"text": item["content"]}],
                }
                for item in normalized_messages
            ],
            "generationConfig": {
                "maxOutputTokens": max(requested_max_tokens, self.min_output_tokens),
            },
        }
        if system_text:
            payload["systemInstruction"] = {"parts": [{"text": system_text}]}
        if temperature is not None:
            payload["generationConfig"]["temperature"] = temperature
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
        url = f"{self.base_url}/models/{model}:generateContent"
        headers = {"content-type": "application/json"}

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout_seconds,
                verify=self.verify_ssl if verify_ssl is None else verify_ssl,
            ) as client:
                response = await client.post(url=url, headers=headers, params={"key": self.api_key}, json=payload)
        except httpx.HTTPError as exc:
            raise ExternalAPIError(f"Google request failed: {exc}") from exc

        if response.status_code >= 400:
            raise ExternalAPIError(f"Google request failed with status {response.status_code}: {response.text}")

        try:
            data = response.json()
        except ValueError as exc:
            raise ExternalAPIError("Google response was not valid JSON") from exc

        if not isinstance(data, dict):
            raise ExternalAPIError("Google response must be a JSON object")

        candidates = data.get("candidates")
        if not isinstance(candidates, list) or not candidates:
            raise ExternalAPIError("Google response missing candidates")

        first = candidates[0]
        if not isinstance(first, dict):
            raise ExternalAPIError("Google response candidate is invalid")

        content = first.get("content")
        text = _extract_text(content)
        if not text:
            raise ExternalAPIError("Google response missing assistant content")

        usage = data.get("usageMetadata") if isinstance(data.get("usageMetadata"), dict) else {}
        input_tokens = usage.get("promptTokenCount") if isinstance(usage, dict) else None
        output_tokens = usage.get("candidatesTokenCount") if isinstance(usage, dict) else None

        finish_reason = first.get("finishReason") if isinstance(first.get("finishReason"), str) else "stop"
        return build_openai_like_response(
            provider="google",
            model=model,
            text=text,
            input_tokens=int(input_tokens) if isinstance(input_tokens, int) else None,
            output_tokens=int(output_tokens) if isinstance(output_tokens, int) else None,
            raw_id=str(data.get("responseId") or data.get("name") or "") or None,
            finish_reason=finish_reason,
            extra={"provider_raw": data},
        )
