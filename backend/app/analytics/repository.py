from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.analytics.schemas import AnalysisInput, RecommendationResult
from app.db.models import CompanySnapshot, DailyFactor, RiskFlag, ValuationBand


def _risk_severity(flag_code: str) -> str:
    if "governance" in flag_code or "accounting" in flag_code:
        return "high"
    if "liquidity" in flag_code:
        return "medium"
    return "low"


def _risk_cap(flag_code: str) -> str | None:
    if flag_code in {"governance_red_flag", "accounting_incoherence"}:
        return "ATTENDRE"
    if flag_code == "liquidity_critical":
        return "ACHAT_PRUDENT"
    return None


async def upsert_daily_factor(
    session: AsyncSession,
    *,
    payload: AnalysisInput,
    result: RecommendationResult,
    factor_date: date,
) -> DailyFactor:
    existing = await session.scalar(
        select(DailyFactor).where(
            DailyFactor.company_symbol == payload.symbol,
            DailyFactor.factor_date == factor_date,
        )
    )

    values = {
        "financial_quality_score": result.factor_scores.financial_quality,
        "valuation_score": result.factor_scores.valuation,
        "dividend_score": result.factor_scores.dividend,
        "growth_capital_score": result.factor_scores.growth_capital,
        "liquidity_marketability_score": result.factor_scores.liquidity_marketability,
        "technical_regime_score": result.factor_scores.technical_regime,
        "sentiment_context_score": result.factor_scores.sentiment_context,
        "coverage_ratio": result.data_coverage,
        "total_score": result.score,
        "recommendation": result.recommendation,
        "confidence_score": result.confidence,
        "flags_json": {
            "caps_applied": result.caps_applied,
            "red_flags": result.red_flags,
        },
    }

    if existing is None:
        row = DailyFactor(company_symbol=payload.symbol, factor_date=factor_date, **values)
        session.add(row)
        await session.commit()
        await session.refresh(row)
        return row

    for key, value in values.items():
        setattr(existing, key, value)

    await session.commit()
    await session.refresh(existing)
    return existing


async def upsert_company_snapshot(
    session: AsyncSession,
    *,
    payload: AnalysisInput,
    result: RecommendationResult,
    snapshot_date: date,
) -> CompanySnapshot:
    existing = await session.scalar(select(CompanySnapshot).where(CompanySnapshot.company_symbol == payload.symbol))

    values = {
        "snapshot_date": snapshot_date,
        "total_score": result.score,
        "recommendation": result.recommendation,
        "confidence_score": result.confidence,
        "data_coverage": result.data_coverage,
        "measured_fields": payload.measured_fields,
        "estimated_fields": payload.estimated_fields,
        "missing_fields": {"items": payload.missing_fields},
        "summary_flags": {
            "caps_applied": result.caps_applied,
            "red_flags": result.red_flags,
        },
    }

    if existing is None:
        row = CompanySnapshot(company_symbol=payload.symbol, **values)
        session.add(row)
        await session.commit()
        await session.refresh(row)
        return row

    for key, value in values.items():
        setattr(existing, key, value)

    await session.commit()
    await session.refresh(existing)
    return existing


async def replace_risk_flags(
    session: AsyncSession,
    *,
    symbol: str,
    snapshot_date: date,
    red_flags: list[str],
) -> int:
    await session.execute(
        delete(RiskFlag).where(
            RiskFlag.company_symbol == symbol,
            RiskFlag.snapshot_date == snapshot_date,
        )
    )

    for code in red_flags:
        session.add(
            RiskFlag(
                company_symbol=symbol,
                snapshot_date=snapshot_date,
                flag_code=code,
                severity=_risk_severity(code),
                description=code.replace("_", " "),
                cap_recommendation=_risk_cap(code),
                is_active=True,
            )
        )

    await session.commit()
    return len(red_flags)


async def upsert_valuation_band(
    session: AsyncSession,
    *,
    symbol: str,
    snapshot_date: date,
    margin_of_safety: float | None,
) -> ValuationBand:
    method = "relative_multiples_prudent"
    existing = await session.scalar(
        select(ValuationBand).where(
            ValuationBand.company_symbol == symbol,
            ValuationBand.snapshot_date == snapshot_date,
            ValuationBand.method == method,
        )
    )

    # Placeholder deterministic band while market value model is not wired.
    fair_value = Decimal("100.00")
    if margin_of_safety is None:
        lower = None
        upper = None
    else:
        safety = Decimal(str(max(0.0, min(0.95, margin_of_safety))))
        lower = fair_value * (Decimal("1.00") - safety)
        upper = fair_value * (Decimal("1.00") + safety)

    values = {
        "lower_bound": lower,
        "fair_value": fair_value,
        "upper_bound": upper,
        "margin_of_safety": margin_of_safety,
    }

    if existing is None:
        row = ValuationBand(
            company_symbol=symbol,
            snapshot_date=snapshot_date,
            method=method,
            currency="XOF",
            **values,
        )
        session.add(row)
        await session.commit()
        await session.refresh(row)
        return row

    for key, value in values.items():
        setattr(existing, key, value)

    await session.commit()
    await session.refresh(existing)
    return existing
