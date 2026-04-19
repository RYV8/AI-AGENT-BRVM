from __future__ import annotations

from app.core.exceptions import ExternalAPIError, ProviderNotConfiguredError, RoutingError
from app.llm.clients.openai_compat import OpenAICompatClient
from app.llm.router import build_default_router
from app.realtime.types import RealtimeEventPayload


class RealtimeExplainer:
    async def explain(self, event: RealtimeEventPayload, profile: str = "route_short") -> tuple[str | None, str]:
        try:
            router = build_default_router()
            model = router.select_model(profile)
            client = OpenAICompatClient.from_settings()
        except (RoutingError, ProviderNotConfiguredError):
            return None, "unavailable"

        prompt = (
            "Ecris une explication ultra-courte (max 25 mots) en francais, factuelle, "
            "sans conseil d'execution automatique, pour cet evenement intraday BRVM: "
            f"{event.message}. Contexte: {event.context}"
        )

        try:
            response = await client.chat_completions(
                model=model.model_id,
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
