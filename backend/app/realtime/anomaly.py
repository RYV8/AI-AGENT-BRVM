from __future__ import annotations

from dataclasses import dataclass, field

from app.realtime.types import IntradaySnapshot, IntradayThresholds, RealtimeEventPayload


@dataclass
class SnapshotCache:
    by_symbol: dict[str, list[IntradaySnapshot]] = field(default_factory=dict)

    def push(self, snapshot: IntradaySnapshot, max_points: int = 30) -> None:
        bucket = self.by_symbol.setdefault(snapshot.company_symbol, [])
        bucket.append(snapshot)
        if len(bucket) > max_points:
            del bucket[0 : len(bucket) - max_points]

    def recent(self, symbol: str) -> list[IntradaySnapshot]:
        return list(self.by_symbol.get(symbol, []))


def _severity_from_pct(change_pct: float, thresholds: IntradayThresholds) -> str:
    value = abs(change_pct)
    if value >= thresholds.price_change_pct_critical:
        return "critical"
    if value >= thresholds.price_change_pct_warn:
        return "warning"
    return "info"


def detect_intraday_events(
    snapshot: IntradaySnapshot,
    *,
    recent: list[IntradaySnapshot],
    thresholds: IntradayThresholds,
) -> list[RealtimeEventPayload]:
    events: list[RealtimeEventPayload] = []

    if snapshot.day_change_pct is not None and abs(snapshot.day_change_pct) >= thresholds.price_change_pct_info:
        severity = _severity_from_pct(snapshot.day_change_pct, thresholds)
        events.append(
            RealtimeEventPayload(
                event_type="price_change",
                severity=severity,
                company_symbol=snapshot.company_symbol,
                timestamp=snapshot.snapshot_time,
                message=(
                    f"Variation intraday {snapshot.company_symbol}: {snapshot.day_change_pct:.2f}%"
                ),
                context={
                    "day_change_pct": snapshot.day_change_pct,
                    "last_price": snapshot.last_price,
                    "source": snapshot.source_domain,
                },
            )
        )

    if recent:
        prev = recent[-1]
        if prev.cumulative_volume is None and snapshot.cumulative_volume:
            events.append(
                RealtimeEventPayload(
                    event_type="first_trade",
                    severity="info",
                    company_symbol=snapshot.company_symbol,
                    timestamp=snapshot.snapshot_time,
                    message=f"Premier echange detecte pour {snapshot.company_symbol}",
                    context={
                        "volume": snapshot.cumulative_volume,
                        "source": snapshot.source_domain,
                    },
                )
            )

        valid_volumes = [item.cumulative_volume for item in recent if item.cumulative_volume is not None]
        if snapshot.cumulative_volume is not None and valid_volumes:
            avg_volume = sum(valid_volumes) / len(valid_volumes)
            if avg_volume > 0:
                ratio = snapshot.cumulative_volume / avg_volume
                if ratio >= thresholds.volume_spike_ratio_warn:
                    severity = "critical" if ratio >= thresholds.volume_spike_ratio_critical else "warning"
                    events.append(
                        RealtimeEventPayload(
                            event_type="volume_spike",
                            severity=severity,
                            company_symbol=snapshot.company_symbol,
                            timestamp=snapshot.snapshot_time,
                            message=f"Volume anormal {snapshot.company_symbol}: x{ratio:.2f}",
                            context={
                                "volume_ratio": ratio,
                                "current_volume": snapshot.cumulative_volume,
                                "avg_recent_volume": round(avg_volume, 2),
                            },
                        )
                    )

        recent_prices = [item.last_price for item in recent]
        if recent_prices:
            high = max(recent_prices)
            low = min(recent_prices)
            if high > 0 and snapshot.last_price >= high * (1 + thresholds.breakout_ratio):
                events.append(
                    RealtimeEventPayload(
                        event_type="breakout_up",
                        severity="warning",
                        company_symbol=snapshot.company_symbol,
                        timestamp=snapshot.snapshot_time,
                        message=f"Breakout haussier detecte pour {snapshot.company_symbol}",
                        context={
                            "last_price": snapshot.last_price,
                            "recent_high": high,
                        },
                    )
                )
            if low > 0 and snapshot.last_price <= low * (1 - thresholds.breakout_ratio):
                events.append(
                    RealtimeEventPayload(
                        event_type="breakout_down",
                        severity="warning",
                        company_symbol=snapshot.company_symbol,
                        timestamp=snapshot.snapshot_time,
                        message=f"Breakout baissier detecte pour {snapshot.company_symbol}",
                        context={
                            "last_price": snapshot.last_price,
                            "recent_low": low,
                        },
                    )
                )

    return events
