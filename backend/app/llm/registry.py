from __future__ import annotations

from app.common.constants import (
    OPENAI_COMPAT_SUPPORTED_MODELS,
    OPTIONAL_ANTHROPIC_MODELS,
    OPTIONAL_GOOGLE_MODELS,
    SUPPORTED_ROUTER_PROFILES,
)
from app.core.config import Settings
from app.llm.types import ModelRegistry, ModelSpec


def _build_models() -> dict[str, ModelSpec]:
    models: dict[str, ModelSpec] = {}

    for name in OPENAI_COMPAT_SUPPORTED_MODELS:
        models[name] = ModelSpec(
            model_id=name,
            provider="openai_compat",
            supports_vision=name in {"gpt-5.4", "kimi-k2.5"},
            supports_web_search=name in {"gpt-5.4"},
        )

    for name in OPTIONAL_ANTHROPIC_MODELS:
        models[name] = ModelSpec(
            model_id=name,
            provider="anthropic",
            supports_vision=False,
            supports_web_search=False,
        )

    for name in OPTIONAL_GOOGLE_MODELS:
        models[name] = ModelSpec(
            model_id=name,
            provider="google",
            supports_vision=name in {"gemini-2.5-flash", "gemini-2.5-flash-live"},
            supports_web_search=name in {"gemini-2.5-pro"},
        )

    return models


def _build_profiles() -> dict[str, tuple[str, ...]]:
    profiles: dict[str, tuple[str, ...]] = {
        "coding_default": (
            "gpt-5.3-codex",
            "gpt-5.4",
            "claude-sonnet-4-6",
        ),
        "report_standard": (
            "gpt-5.4",
            "claude-sonnet-4-6",
            "gemini-2.5-pro",
            "gpt-5.4-mini",
        ),
        "report_premium": (
            "gpt-5.4-pro",
            "claude-opus-4-7",
            "gpt-5.4",
        ),
        "extract_fast": (
            "gpt-5.4-mini",
            "claude-haiku-4-5",
            "gemini-2.5-flash",
            "gpt-5.4-nano",
        ),
        "route_short": (
            "gpt-5.4-nano",
            "gemini-2.5-flash-lite",
            "gpt-5.4-mini",
        ),
        "long_context": (
            "kimi-k2.5",
            "gpt-5.4",
            "gemini-2.5-pro",
            "glm-5.1",
        ),
        "research_web": (
            "gpt-5.4",
            "gemini-2.5-pro",
            "claude-sonnet-4-6",
            "gpt-5.4-mini",
        ),
        "vision_rescue": (
            "gpt-5.4",
            "gemini-2.5-flash",
            "kimi-k2.5",
        ),
    }

    missing_profiles = [profile for profile in SUPPORTED_ROUTER_PROFILES if profile not in profiles]
    if missing_profiles:
        raise ValueError(f"Missing routing profiles: {missing_profiles}")

    return profiles


def build_default_registry(_settings: Settings | None = None) -> ModelRegistry:
    # Registry shape does not depend on runtime credentials.
    # Provider availability is handled by LLMRouter.
    return ModelRegistry(
        models=_build_models(),
        profiles=_build_profiles(),
    )
