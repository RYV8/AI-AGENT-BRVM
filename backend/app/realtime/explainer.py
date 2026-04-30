from __future__ import annotations

from app.core.exceptions import ExternalAPIError, ProviderNotConfiguredError, RoutingError
from app.llm.factory import build_default_provider_factory
from app.llm.router import build_default_router
from app.realtime.types import RealtimeEventPayload


class RealtimeExplainer:
    async def explain(self, event: RealtimeEventPayload, profile: str = "route_short") -> tuple[str | None, str]:
        try:
            router = build_default_router()
            model = router.select_model(profile)
            provider_factory = build_default_provider_factory()
        except (RoutingError, ProviderNotConfiguredError):
            return None, "unavailable"

        prompt = (
            "Ecris une explication ultra-courte (max 25 mots) en francais, factuelle, "
            "sans conseil d'execution automatique, pour cet evenement intraday BRVM: "
            f"{event.message}. Contexte: {event.context}"
        )

        try:
            response = await provider_factory.chat_completions(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=80,
                temperature=0.1,
            )
        except ExternalAPIError:
            return None, "failed"

        try:
            content = response["choices"][0]["message"]["content"]
        except Exception:
            return None, "failed"

        explanation = str(content).strip()
        if not explanation:
            return None, "failed"
        return explanation, "ok"
