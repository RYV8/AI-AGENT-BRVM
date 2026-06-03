from __future__ import annotations

import time
import uuid
from collections.abc import Mapping, Sequence
from typing import Any


def _extract_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, Mapping):
        for key in ("text", "content", "message"):
            if key in value:
                text = _extract_text(value.get(key))
                if text:
                    return text
        if "parts" in value:
            return _extract_text(value.get("parts"))
        pieces = [_extract_text(item) for item in value.values()]
        return "\n".join(piece for piece in pieces if piece)
    if isinstance(value, Sequence) and not isinstance(value, (bytes, bytearray)):
        pieces = [_extract_text(item) for item in value]
        return "\n".join(piece for piece in pieces if piece)
    return str(value).strip()


def split_system_messages(messages: Sequence[Mapping[str, Any]]) -> tuple[str | None, list[dict[str, str]]]:
    system_parts: list[str] = []
    normalized: list[dict[str, str]] = []

    for item in messages:
        role = str(item.get("role") or "user").strip().lower()
        content = _extract_text(item.get("content") if isinstance(item, Mapping) else item)
        if not content:
            continue

        if role == "system":
            system_parts.append(content)
            continue

        normalized_role = "assistant" if role == "assistant" else "user"
        normalized.append({"role": normalized_role, "content": content})

    system_text = "\n\n".join(system_parts).strip() or None
    return system_text, normalized


def build_openai_like_response(
    *,
    provider: str,
    model: str,
    text: str,
    input_tokens: int | None = None,
    output_tokens: int | None = None,
    raw_id: str | None = None,
    finish_reason: str | None = "stop",
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    response: dict[str, Any] = {
        "id": raw_id or f"{provider}-{uuid.uuid4().hex}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "provider": provider,
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": text,
                },
                "finish_reason": finish_reason or "stop",
            }
        ],
    }

    usage: dict[str, int] = {}
    if input_tokens is not None:
        usage["prompt_tokens"] = int(input_tokens)
    if output_tokens is not None:
        usage["completion_tokens"] = int(output_tokens)
    if usage:
        if input_tokens is not None and output_tokens is not None:
            usage["total_tokens"] = int(input_tokens) + int(output_tokens)
        response["usage"] = usage

    if extra:
        response.update(extra)
    return response

