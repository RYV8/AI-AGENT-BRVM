from __future__ import annotations

from fastapi import APIRouter, WebSocket

from app.realtime.bus import EVENT_BUS

router = APIRouter(tags=["websocket"])


@router.websocket("/ws/market")
async def ws_market(websocket: WebSocket) -> None:
    await websocket.accept()
    await EVENT_BUS.websocket_stream(websocket)
