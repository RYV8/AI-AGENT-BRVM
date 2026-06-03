from __future__ import annotations

from app.api.router import api_router


def test_ws_market_route_registered() -> None:
    websocket_paths = {
        getattr(route, "path", "")
        for route in api_router.routes
        if hasattr(route, "path")
    }
    assert "/ws/market" in websocket_paths
