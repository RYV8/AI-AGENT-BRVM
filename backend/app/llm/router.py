from __future__ import annotations

from app.core.config import Settings, get_settings
from app.core.exceptions import RoutingError
from app.llm.registry import build_default_registry
from app.llm.types import ModelRegistry, ModelSpec


class LLMRouter:
    def __init__(self, settings: Settings, registry: ModelRegistry) -> None:
        self.settings = settings
        self.registry = registry

    def _provider_is_enabled(self, provider: str) -> bool:
        return self.settings.provider_state().get(provider, False)

    def fallback_chain(
        self,
        profile: str,
        excluded_models: set[str] | None = None,
    ) -> list[ModelSpec]:
        excluded = excluded_models or set()
        resolved: list[ModelSpec] = []

        for model_id in self.registry.profile_chain(profile):
            if model_id in excluded:
                continue

            model = self.registry.models.get(model_id)
            if not model:
                continue

            if self._provider_is_enabled(model.provider):
                resolved.append(model)

        return resolved

    def select_model(
        self,
        profile: str,
        excluded_models: set[str] | None = None,
    ) -> ModelSpec:
        chain = self.fallback_chain(profile=profile, excluded_models=excluded_models)
        if not chain:
            raise RoutingError(f"No available model for profile '{profile}'")
        return chain[0]


def build_default_router(settings: Settings | None = None) -> LLMRouter:
    resolved_settings = settings or get_settings()
    registry = build_default_registry(resolved_settings)
    return LLMRouter(settings=resolved_settings, registry=registry)
