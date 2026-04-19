from __future__ import annotations

import asyncio
import json
from dataclasses import asdict
from datetime import datetime
from typing import AsyncIterator

from app.realtime.types import RealtimeEventPayload


class RealtimeEventBus:
    def __init__(self, maxsize: int = 1000) -> None:
        self._subscribers: dict[int, asyncio.Queue[dict]] = {}
        self._counter = 0
        self._maxsize = maxsize

    async def publish(self, event: RealtimeEventPayload, *, explanation: str | None = None) -> None:
        payload = {
            **asdict(event),
            "timestamp": event.timestamp.isoformat(),
            "explanation": explanation,
        }
        stale: list[int] = []
        for key, queue in self._subscribers.items():
            try:
                queue.put_nowait(payload)
            except asyncio.QueueFull:
                stale.append(key)
        for key in stale:
            self._subscribers.pop(key, None)

    async def subscribe(self) -> tuple[int, asyncio.Queue[dict]]:
        self._counter += 1
        subscriber_id = self._counter
        queue: asyncio.Queue[dict] = asyncio.Queue(maxsize=self._maxsize)
        self._subscribers[subscriber_id] = queue
        return subscriber_id, queue

    def unsubscribe(self, subscriber_id: int) -> None:
        self._subscribers.pop(subscriber_id, None)

    async def sse_stream(self) -> AsyncIterator[str]:
        subscriber_id, queue = await self.subscribe()
        try:
            while True:
                try:
                    payload = await asyncio.wait_for(queue.get(), timeout=30)
                    yield f"event: market_event\ndata: {json.dumps(payload, ensure_ascii=True)}\n\n"
                except asyncio.TimeoutError:
                    heartbeat = {"type": "heartbeat", "timestamp": datetime.utcnow().isoformat()}
                    yield f"event: heartbeat\ndata: {json.dumps(heartbeat, ensure_ascii=True)}\n\n"
        finally:
            self.unsubscribe(subscriber_id)

    async def websocket_stream(self, websocket) -> None:
        subscriber_id, queue = await self.subscribe()
        try:
            while True:
                payload = await queue.get()
                await websocket.send_json(payload)
        finally:
            self.unsubscribe(subscriber_id)


EVENT_BUS = RealtimeEventBus()
