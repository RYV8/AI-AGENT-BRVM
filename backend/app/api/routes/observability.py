from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import require_endpoint_access
from app.db.models import AnalysisRun, AppSession, AuthAuditEvent
from app.db.session import get_db_session

router = APIRouter(prefix="/api/v1/admin/observability", tags=["observability"])
FAILED_LOGIN_ALERT_THRESHOLD = 10
LLM_FALLBACK_ALERT_THRESHOLD = 1


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


async def _count(db: AsyncSession, statement) -> int:
    value = await db.scalar(statement)
    return int(value or 0)


async def _build_auth_event_counts(db: AsyncSession, *, since: datetime) -> list[dict[str, object]]:
    rows = await db.execute(
        select(AuthAuditEvent.event_type, AuthAuditEvent.event_status, func.count())
        .where(AuthAuditEvent.created_at >= since)
        .group_by(AuthAuditEvent.event_type, AuthAuditEvent.event_status)
        .order_by(AuthAuditEvent.event_type, AuthAuditEvent.event_status)
    )
    return [
        {
            "event_type": event_type,
            "event_status": event_status,
            "count": int(count),
        }
        for event_type, event_status, count in rows.all()
    ]


async def _build_provider_usage(db: AsyncSession, *, since: datetime) -> list[dict[str, object]]:
    rows = await db.execute(
        select(AnalysisRun.provider_used, func.count())
        .where(AnalysisRun.started_at >= since)
        .group_by(AnalysisRun.provider_used)
        .order_by(AnalysisRun.provider_used)
    )
    return [
        {
            "provider": provider or "unknown",
            "count": int(count),
        }
        for provider, count in rows.all()
    ]


async def _build_budget_guardrail_usage(db: AsyncSession, *, since: datetime) -> dict[str, int]:
    rows = await db.execute(
        select(AnalysisRun.metadata_json).where(AnalysisRun.started_at >= since)
    )
    budget_guardrail_runs = 0
    budget_exceeded_runs = 0
    second_opinion_blocked_runs = 0
    for (metadata,) in rows.all():
        if not isinstance(metadata, dict):
            continue
        if metadata.get("budget_guardrail_applied"):
            budget_guardrail_runs += 1
        if metadata.get("budget_exceeded"):
            budget_exceeded_runs += 1
        if metadata.get("second_opinion_blocked_by_budget"):
            second_opinion_blocked_runs += 1
    return {
        "budget_guardrail_runs_24h": budget_guardrail_runs,
        "budget_exceeded_runs_24h": budget_exceeded_runs,
        "second_opinion_blocked_24h": second_opinion_blocked_runs,
    }


@router.get("/summary")
async def observability_summary(
    _service_secret: None = Depends(require_endpoint_access("admin_observability.summary")),
    db: AsyncSession = Depends(get_db_session),
) -> dict[str, object]:
    now = _utc_now()
    window_15m = now - timedelta(minutes=15)
    window_24h = now - timedelta(hours=24)

    auth_event_counts = await _build_auth_event_counts(db, since=window_24h)
    login_failed_15m = await _count(
        db,
        select(func.count()).select_from(AuthAuditEvent).where(
            AuthAuditEvent.event_type == "login",
            AuthAuditEvent.event_status == "failed",
            AuthAuditEvent.created_at >= window_15m,
        ),
    )
    login_success_24h = await _count(
        db,
        select(func.count()).select_from(AuthAuditEvent).where(
            AuthAuditEvent.event_type == "login",
            AuthAuditEvent.event_status == "success",
            AuthAuditEvent.created_at >= window_24h,
        ),
    )
    signup_24h = await _count(
        db,
        select(func.count()).select_from(AuthAuditEvent).where(
            AuthAuditEvent.event_type == "signup",
            AuthAuditEvent.created_at >= window_24h,
        ),
    )
    logout_24h = await _count(
        db,
        select(func.count()).select_from(AuthAuditEvent).where(
            AuthAuditEvent.event_type == "logout",
            AuthAuditEvent.created_at >= window_24h,
        ),
    )
    password_reset_24h = await _count(
        db,
        select(func.count()).select_from(AuthAuditEvent).where(
            AuthAuditEvent.event_type == "password_reset_requested",
            AuthAuditEvent.created_at >= window_24h,
        ),
    )

    active_sessions = await _count(
        db,
        select(func.count()).select_from(AppSession).where(
            AppSession.revoked_at.is_(None),
            AppSession.expires_at > now,
        ),
    )
    revoked_sessions_24h = await _count(
        db,
        select(func.count()).select_from(AppSession).where(
            AppSession.revoked_at.is_not(None),
            AppSession.revoked_at >= window_24h,
        ),
    )
    expiring_sessions_24h = await _count(
        db,
        select(func.count()).select_from(AppSession).where(
            AppSession.revoked_at.is_(None),
            AppSession.expires_at > now,
            AppSession.expires_at <= now + timedelta(hours=24),
        ),
    )

    analysis_runs_24h = await _count(
        db,
        select(func.count()).select_from(AnalysisRun).where(AnalysisRun.started_at >= window_24h),
    )
    analysis_completed_24h = await _count(
        db,
        select(func.count()).select_from(AnalysisRun).where(
            AnalysisRun.status == "completed",
            AnalysisRun.started_at >= window_24h,
        ),
    )
    analysis_failed_24h = await _count(
        db,
        select(func.count()).select_from(AnalysisRun).where(
            AnalysisRun.status == "failed",
            AnalysisRun.started_at >= window_24h,
        ),
    )
    fallback_runs_24h = await _count(
        db,
        select(func.count()).select_from(AnalysisRun).where(
            AnalysisRun.fallback_count > 0,
            AnalysisRun.started_at >= window_24h,
        ),
    )
    average_latency_ms_24h = await db.scalar(
        select(func.avg(AnalysisRun.llm_latency_ms)).where(AnalysisRun.started_at >= window_24h)
    )
    provider_usage_24h = await _build_provider_usage(db, since=window_24h)
    budget_guardrail_usage_24h = await _build_budget_guardrail_usage(db, since=window_24h)

    alerts: list[dict[str, object]] = [
        {
            "key": "auth.failed_login_spike",
            "severity": "warning",
            "triggered": login_failed_15m >= FAILED_LOGIN_ALERT_THRESHOLD,
            "value": login_failed_15m,
            "threshold": FAILED_LOGIN_ALERT_THRESHOLD,
            "window_minutes": 15,
            "message": (
                "Les echecs de connexion ont depasse le seuil d'alerte sur les 15 dernieres minutes."
                if login_failed_15m >= FAILED_LOGIN_ALERT_THRESHOLD
                else "Le volume d'echecs de connexion reste sous le seuil d'alerte."
            ),
        },
        {
            "key": "llm.fallback_activity",
            "severity": "info",
            "triggered": fallback_runs_24h >= LLM_FALLBACK_ALERT_THRESHOLD,
            "value": fallback_runs_24h,
            "threshold": LLM_FALLBACK_ALERT_THRESHOLD,
            "window_hours": 24,
            "message": (
                "Des repliements LLM ont ete observes sur les 24 dernieres heures."
                if fallback_runs_24h >= LLM_FALLBACK_ALERT_THRESHOLD
                else "Aucun repliement LLM n'a ete observe sur les 24 dernieres heures."
            ),
        },
    ]

    return {
        "status": "ok",
        "generated_at": now.isoformat(),
        "windows": {
            "auth_minutes": 15,
            "summary_hours": 24,
        },
        "auth": {
            "events_24h": auth_event_counts,
            "signup_24h": signup_24h,
            "login_success_24h": login_success_24h,
            "login_failed_15m": login_failed_15m,
            "logout_24h": logout_24h,
            "password_reset_24h": password_reset_24h,
        },
        "sessions": {
            "active": active_sessions,
            "revoked_24h": revoked_sessions_24h,
            "expiring_24h": expiring_sessions_24h,
        },
        "llm": {
            "analysis_runs_24h": analysis_runs_24h,
            "analysis_completed_24h": analysis_completed_24h,
            "analysis_failed_24h": analysis_failed_24h,
            "fallback_runs_24h": fallback_runs_24h,
            "average_latency_ms_24h": float(average_latency_ms_24h) if average_latency_ms_24h is not None else None,
            "provider_usage_24h": provider_usage_24h,
            **budget_guardrail_usage_24h,
        },
        "alerts": alerts,
    }
