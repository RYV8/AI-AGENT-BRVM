from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from app.core.exceptions import RoutingError


@dataclass(frozen=True)
class ModelSpec:
    model_id: str
    provider: str
    supports_vision: bool = False
    supports_web_search: bool = False


@dataclass(frozen=True)
class ModelRegistry:
    models: Mapping[str, ModelSpec]
    profiles: Mapping[str, tuple[str, ...]]

    @property
    def profile_names(self) -> list[str]:
        return sorted(self.profiles.keys())

    def profile_chain(self, profile: str) -> tuple[str, ...]:
        chain = self.profiles.get(profile)
        if not chain:
            raise RoutingError(f"Unknown LLM profile: {profile}")
        return chain
