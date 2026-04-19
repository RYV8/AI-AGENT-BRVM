from __future__ import annotations

from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.analytics.recommendation import RecommendationEngine
from app.analytics.repository import (
    replace_risk_flags,
    upsert_company_snapshot,
    upsert_daily_factor,
    upsert_valuation_band,
)
from app.analytics.schemas import AnalysisInput, RecommendationResult
from app.analytics.snapshots import build_company_snapshot


class AnalyticsService:
    def __init__(self, engine: RecommendationEngine | None = None) -> None:
        self.engine = engine or RecommendationEngine()

    async def evaluate_and_persist(
        self,
        session: AsyncSession,
        *,
        payload: AnalysisInput,
        as_of_date: date | None = None,
    ) -> tuple[RecommendationResult, dict]:
        snapshot_date = as_of_date or date.today()
        result = self.engine.evaluate(payload)

        await upsert_daily_factor(
            session,
            payload=payload,
            result=result,
            factor_date=snapshot_date,
        )
        await upsert_company_snapshot(
            session,
            payload=payload,
            result=result,
            snapshot_date=snapshot_date,
        )
        await replace_risk_flags(
            session,
            symbol=payload.symbol,
            snapshot_date=snapshot_date,
            red_flags=result.red_flags,
        )
        await upsert_valuation_band(
            session,
            symbol=payload.symbol,
            snapshot_date=snapshot_date,
            margin_of_safety=payload.valuation.margin_of_safety,
        )

        return result, build_company_snapshot(result, payload)
