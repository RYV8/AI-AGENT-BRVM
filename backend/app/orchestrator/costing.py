from __future__ import annotations

from app.core.config import Settings

# Approximate prices per 1K tokens in USD.
# They are used for budget guardrails and observability, not billing.
MODEL_PRICING_USD_PER_1K: dict[str, tuple[float, float]] = {
    "gpt-5.4": (0.0050, 0.0150),
    "gpt-5.4-pro": (0.0150, 0.0600),
    "gpt-5.4-mini": (0.0010, 0.0030),
    "gpt-5.4-nano": (0.0002, 0.0008),
    "gpt-5.3-codex": (0.0040, 0.0120),
    "kimi-k2.5": (0.0020, 0.0060),
    "glm-5.1": (0.0015, 0.0040),
    "claude-sonnet-4-6": (0.0030, 0.0150),
    "claude-opus-4-7": (0.0150, 0.0750),
    "claude-haiku-4-5": (0.0008, 0.0040),
    "gemini-2.5-pro": (0.0035, 0.0100),
    "gemini-2.5-flash": (0.0009, 0.0030),
    "gemini-2.5-flash-lite": (0.0005, 0.0018),
    "gemini-2.5-flash-live": (0.0012, 0.0035),
}

DEFAULT_PRICE_PER_1K: tuple[float, float] = (0.0030, 0.0090)


def estimate_llm_cost_usd(
    *,
    model_id: str,
    prompt_tokens: int | None,
    completion_tokens: int | None,
) -> float:
    input_rate, output_rate = MODEL_PRICING_USD_PER_1K.get(model_id, DEFAULT_PRICE_PER_1K)
    in_tokens = max(0, int(prompt_tokens or 0))
    out_tokens = max(0, int(completion_tokens or 0))
    value = ((in_tokens / 1000.0) * input_rate) + ((out_tokens / 1000.0) * output_rate)
    return round(value, 6)


def budget_for_profile(settings: Settings, profile: str) -> float:
    if profile == "report_standard":
        return settings.llm_budget_report_standard_usd
    if profile == "report_premium":
        return settings.llm_budget_report_premium_usd
    if profile == "route_short":
        return settings.llm_budget_route_short_usd
    if profile == "research_web":
        return settings.llm_budget_research_web_usd
    if profile == "extract_fast":
        return settings.llm_budget_extract_fast_usd
    if profile == "long_context":
        return settings.llm_budget_long_context_usd
    return settings.llm_budget_default_usd
