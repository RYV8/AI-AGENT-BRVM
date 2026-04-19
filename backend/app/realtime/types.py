from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class IntradaySnapshot:
    company_symbol: str
    snapshot_time: datetime
    last_price: float
    cumulative_volume: int | None
    source_domain: str
    day_change_pct: float | None = None


@dataclass(frozen=True)
class RealtimeEventPayload:
    event_type: str
    severity: str
    company_symbol: str
    timestamp: datetime
    message: str
    context: dict


@dataclass(frozen=True)
class IntradayThresholds:
    price_change_pct_info: float = 2.0
    price_change_pct_warn: float = 4.0
    price_change_pct_critical: float = 7.5
    volume_spike_ratio_warn: float = 2.0
    volume_spike_ratio_critical: float = 3.5
    breakout_ratio: float = 0.03
