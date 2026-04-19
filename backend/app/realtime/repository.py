from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AlertDispatch, PriceIntraday, RealtimeEvent, SourceRegistry
from app.realtime.types import IntradaySnapshot, RealtimeEventPayload


async def _get_source_id(session: AsyncSession, source_domain: str) -> str:
    source = await session.scalar(select(SourceRegistry).where(SourceRegistry.domain == source_domain))
    if source is None:
        raise ValueError(f"Unknown source domain: {source_domain}")
    return source.id


async def store_intraday_snapshot(
    session: AsyncSession,
    *,
    snapshot: IntradaySnapshot,
    source_payload_id: str | None = None,
) -> PriceIntraday:
    source_id = await _get_source_id(session, snapshot.source_domain)
    existing = await session.scalar(
        select(PriceIntraday).where(
            PriceIntraday.company_symbol == snapshot.company_symbol,
            PriceIntraday.snapshot_time == snapshot.snapshot_time,
            PriceIntraday.source_id == source_id,
        )
    )

    if existing is None:
        row = PriceIntraday(
            company_symbol=snapshot.company_symbol,
            snapshot_time=snapshot.snapshot_time,
            last_price=Decimal(str(snapshot.last_price)),
            day_change_pct=snapshot.day_change_pct,
            cumulative_volume=snapshot.cumulative_volume,
            source_id=source_id,
            source_payload_id=source_payload_id,
            metadata_json={"source_domain": snapshot.source_domain},
        )
        session.add(row)
        await session.commit()
        await session.refresh(row)
        return row

    existing.last_price = Decimal(str(snapshot.last_price))
    existing.day_change_pct = snapshot.day_change_pct
    existing.cumulative_volume = snapshot.cumulative_volume
    existing.source_payload_id = source_payload_id
    await session.commit()
    await session.refresh(existing)
    return existing


async def store_realtime_event(
    session: AsyncSession,
    *,
    payload: RealtimeEventPayload,
    llm_explanation: str | None,
    llm_status: str,
) -> RealtimeEvent:
    row = RealtimeEvent(
        event_type=payload.event_type,
        severity=payload.severity,
        company_symbol=payload.company_symbol,
        event_time=payload.timestamp,
        message=payload.message,
        context_json=payload.context,
        llm_explanation=llm_explanation,
        llm_status=llm_status,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row


async def update_realtime_event_explanation(
    session: AsyncSession,
    *,
    event_id: str,
    llm_explanation: str | None,
    llm_status: str,
) -> RealtimeEvent | None:
    row = await session.scalar(select(RealtimeEvent).where(RealtimeEvent.id == event_id))
    if row is None:
        return None

    row.llm_explanation = llm_explanation
    row.llm_status = llm_status
    await session.commit()
    await session.refresh(row)
    return row


async def mark_dispatch(
    session: AsyncSession,
    *,
    event_id: str,
    channel: str,
    status: str,
    error_message: str | None = None,
) -> AlertDispatch:
    row = AlertDispatch(
        event_id=event_id,
        channel=channel,
        dispatch_status=status,
        dispatched_at=datetime.now(timezone.utc) if status == "sent" else None,
        error_message=error_message,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row
