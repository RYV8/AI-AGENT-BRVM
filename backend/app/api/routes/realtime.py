from __future__ import annotations

from fastapi import APIRouter, WebSocket
from fastapi.responses import StreamingResponse

from app.realtime.bus import EVENT_BUS

router = APIRouter(prefix="/realtime", tags=["realtime"])


@router.get("/events/stream")
async def realtime_sse() -> StreamingResponse:
    return StreamingResponse(EVENT_BUS.sse_stream(), media_type="text/event-stream")


@router.websocket("/events/ws")
async def realtime_websocket(websocket: WebSocket) -> None:
    await websocket.accept()
    await EVENT_BUS.websocket_stream(websocket)
