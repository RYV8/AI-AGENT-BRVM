from __future__ import annotations

from app.api.router import api_router


def test_realtime_routes_registered() -> None:
    paths = {route.path for route in api_router.routes}
    assert "/realtime/events/stream" in paths
    assert "/realtime/events/ws" in paths
