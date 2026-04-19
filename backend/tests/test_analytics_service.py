from __future__ import annotations

from datetime import date

from sqlalchemy import select

from app.analytics.schemas import (
    AnalysisInput,
    DividendInputs,
    FinancialInputs,
    LiquidityInputs,
    SentimentInputs,
    TechnicalInputs,
    ValuationInputs,
)
from app.analytics.service import AnalyticsService
from app.db.base import Base
from app.db.models import CompanySnapshot, DailyFactor, RiskFlag, ValuationBand
from app.ingestion.repository import sync_source_registry


def _payload(governance_red_flag: bool = False) -> AnalysisInput:
    return AnalysisInput(
        symbol="SNTS",
        data_coverage=0.88,
        financial=FinancialInputs(
            profit_margin=0.16,
            return_on_equity=0.2,
            debt_to_equity=0.5,
            interest_coverage=5.4,
            cash_conversion=1.05,
            stability_score=0.81,
        ),
        valuation=ValuationInputs(
            pe_ratio=9.5,
            pb_ratio=1.3,
            ev_ebitda=5.7,
            margin_of_safety=0.2,
            sector_relative_percentile=30,
        ),
        dividend=DividendInputs(
            dividend_yield=0.065,
            payout_ratio=0.44,
            growth_years=7,
            continuity_ratio=0.9,
        ),
        liquidity=LiquidityInputs(
            avg_daily_volume=130000,
            trading_frequency_ratio=0.85,
            depth_score=0.74,
            is_critical=False,
        ),
        technical=TechnicalInputs(
            trend_score=0.69,
            volatility_score=0.64,
            relative_position_score=0.71,
        ),
        sentiment=SentimentInputs(sentiment_score=0.2, recency_days=3),
        growth_capital_score=70,
        governance_red_flag=governance_red_flag,
        measured_fields={"revenue": 1000},
        estimated_fields={"sentiment_proxy": 0.2},
        missing_fields=["free_float"],
    )


async def test_analytics_service_persists_outputs(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw["bind"]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with sqlite_async_session_factory() as session:
        # source registry is required by shared metadata constraints.
        await sync_source_registry(session)

        service = AnalyticsService()
        payload = _payload()
        result, snapshot = await service.evaluate_and_persist(session, payload=payload, as_of_date=date(2026, 1, 2))

        assert result.symbol == "SNTS"
        assert snapshot["symbol"] == "SNTS"

        daily = await session.scalar(select(DailyFactor).where(DailyFactor.company_symbol == "SNTS"))
        company_snapshot = await session.scalar(select(CompanySnapshot).where(CompanySnapshot.company_symbol == "SNTS"))
        band = await session.scalar(select(ValuationBand).where(ValuationBand.company_symbol == "SNTS"))

        assert daily is not None
        assert company_snapshot is not None
        assert band is not None
        assert company_snapshot.recommendation == result.recommendation


async def test_analytics_service_writes_risk_flags(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw["bind"]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with sqlite_async_session_factory() as session:
        await sync_source_registry(session)

        service = AnalyticsService()
        payload = _payload(governance_red_flag=True)
        result, _ = await service.evaluate_and_persist(session, payload=payload, as_of_date=date(2026, 1, 3))

        rows = (await session.scalars(select(RiskFlag).where(RiskFlag.company_symbol == "SNTS"))).all()
        assert result.recommendation in {"ATTENDRE", "NE_PAS_ACHETER"}
        assert any(row.flag_code == "governance_red_flag" for row in rows)
