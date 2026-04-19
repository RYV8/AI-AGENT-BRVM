from __future__ import annotations

from dataclasses import dataclass

from app.realtime.types import IntradayThresholds


@dataclass(frozen=True)
class RealtimeConfig:
    polling_minutes: int = 5
    thresholds: IntradayThresholds = IntradayThresholds()
