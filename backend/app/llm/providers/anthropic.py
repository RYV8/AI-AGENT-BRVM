from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from app.core.exceptions import ProviderNotConfiguredError


class AnthropicProvider:
    def __init__(self, api_key: str | None) -> None:
        self.api_key = api_key

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    async def chat(
        self,
        *,
        model: str,
        messages: Sequence[Mapping[str, Any]],
    ) -> dict[str, Any]:
        if not self.is_configured:
            raise ProviderNotConfiguredError("ANTHROPIC_API_KEY is not configured")
        raise NotImplementedError("Anthropic adapter is a TODO-01 placeholder")
