from __future__ import annotations

import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo

from app.realtime.bus import RealtimeEventBus
from app.realtime.types import RealtimeEventPayload


async def _event_bus_publish_subscribe() -> None:
    bus = RealtimeEventBus()
    subscriber_id, queue = await bus.subscribe()

    payload = RealtimeEventPayload(
        event_type="price_change",
        severity="warning",
        company_symbol="SNTS",
        timestamp=datetime(2026, 4, 20, 10, 10, tzinfo=ZoneInfo("Africa/Abidjan")),
        message="Variation intraday SNTS: 4.2%",
        context={"day_change_pct": 4.2},
    )
    await bus.publish(payload, explanation="test")

    received = await asyncio.wait_for(queue.get(), timeout=1.0)
    assert received["event_type"] == "price_change"
    assert received["company_symbol"] == "SNTS"
    assert received["explanation"] == "test"
    bus.unsubscribe(subscriber_id)


def test_event_bus_publish_subscribe_sync_wrapper() -> None:
    asyncio.run(_event_bus_publish_subscribe())
