from __future__ import annotations

import hashlib
import json
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import quote

import httpx
from fastapi import Request
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.billing.catalog import PlanDefinition, get_plan_definition, list_plan_definitions, normalize_plan_code
from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.db.models import AnalysisRun, BillingCheckoutSession, BillingWebhookEvent, PlanSubscription, UserProfile

logger = get_logger(__name__)

STANDARD_FREE_ANALYSIS_QUOTA = 3
DEFAULT_PAYMENT_PROVIDER = "feexpay"
LEGACY_PAYMENT_PROVIDER = "fedapay"
PAYMENT_PROVIDER_ALIASES = (DEFAULT_PAYMENT_PROVIDER, LEGACY_PAYMENT_PROVIDER)
WEBHOOK_SECRET_HEADER_NAMES = (
    "x-feexpay-webhook-secret",
    "x-fedapay-webhook-secret",
    "x-webhook-secret",
)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _coerce_datetime(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
    if not isinstance(value, str) or not value.strip():
        return None

    candidate = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _minor_to_display_amount(amount_minor: int) -> int:
    return int(amount_minor)


def _coerce_non_negative_int(value: Any, default: int) -> int:
    try:
        candidate = int(value)
    except (TypeError, ValueError):
        return default
    return candidate if candidate >= 0 else default


def _build_standard_quota_json(*, used_count: int) -> dict[str, Any]:
    return {
        "analysis_quota": STANDARD_FREE_ANALYSIS_QUOTA,
        "analysis_used": max(0, used_count),
    }


def _normalize_payment_provider(value: str | None) -> str:
    normalized = str(value or "").strip().lower()
    if normalized in {LEGACY_PAYMENT_PROVIDER, DEFAULT_PAYMENT_PROVIDER}:
        return DEFAULT_PAYMENT_PROVIDER
    return normalized or DEFAULT_PAYMENT_PROVIDER


def _provider_is_feexpay(value: str | None) -> bool:
    return _normalize_payment_provider(value) == DEFAULT_PAYMENT_PROVIDER


def _provider_matches_legacy_or_current(column):
    return column.in_(PAYMENT_PROVIDER_ALIASES)


async def _count_requested_analysis_runs(db: AsyncSession, *, profile_id: str) -> int:
    count = await db.scalar(
        select(func.count()).select_from(AnalysisRun).where(AnalysisRun.requested_by_profile_id == profile_id)
    )
    return int(count or 0)


async def _sync_standard_quota_metadata(db: AsyncSession, *, subscription: PlanSubscription) -> bool:
    if normalize_plan_code(subscription.plan_code) != "standard":
        return False

    actual_used = await _count_requested_analysis_runs(db, profile_id=subscription.user_profile_id)
    quota_json = dict(subscription.quota_json or {})
    normalized_quota = _build_standard_quota_json(
        used_count=max(_coerce_non_negative_int(quota_json.get("analysis_used"), 0), actual_used)
    )

    if quota_json == normalized_quota:
        return False

    subscription.quota_json = normalized_quota
    return True


def _normalize_db_datetime(value: datetime | None) -> datetime | None:
    return _coerce_datetime(value)


def _normalize_json_payload(payload: Any) -> dict[str, Any]:
    if isinstance(payload, dict):
        return payload
    raise BillingServiceError(503, "billing_provider_invalid_response", "Reponse paiement invalide.")


def _looks_like_transaction(payload: Any) -> bool:
    return isinstance(payload, dict) and any(
        key in payload
        for key in (
            "status",
            "reference",
            "order_id",
            "custom_metadata",
            "metadata",
            "callback_url",
            "callback_error",
            "callback_info",
            "approved_at",
            "updated_at",
            "payment_url",
            "urlPay",
        )
    )


def _extract_event_type(payload_json: dict[str, Any]) -> str | None:
    for key in ("name", "type", "event"):
        value = payload_json.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()

    status = payload_json.get("status")
    if isinstance(status, str) and status.strip():
        return f"transaction.{status.strip().lower()}"

    data = payload_json.get("data")
    if isinstance(data, dict):
        for key in ("name", "type", "event"):
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()

        status = data.get("status")
        if isinstance(status, str) and status.strip():
            return f"transaction.{status.strip().lower()}"
    return None


def _extract_provider_event_id(payload_json: dict[str, Any]) -> str | None:
    for key in ("id", "event_id", "order_id", "reference"):
        value = payload_json.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()

    data = payload_json.get("data")
    if isinstance(data, dict):
        for key in ("id", "event_id", "order_id", "reference"):
            value = data.get(key)
            if value is not None and str(value).strip():
                return str(value).strip()
    return None


def _extract_transaction_entity(payload_json: dict[str, Any]) -> dict[str, Any]:
    candidates: list[dict[str, Any]] = []

    def collect(candidate: Any) -> None:
        if not isinstance(candidate, dict):
            return
        if _looks_like_transaction(candidate):
            candidates.append(candidate)
        for nested_key in ("entity", "transaction", "object", "data"):
            nested = candidate.get(nested_key)
            if isinstance(nested, dict) and _looks_like_transaction(nested):
                candidates.append(nested)

    collect(payload_json)
    collect(payload_json.get("data"))
    collect(payload_json.get("entity"))
    collect(payload_json.get("transaction"))
    collect(payload_json.get("object"))

    if candidates:
        return candidates[0]
    return {}


def _extract_transaction_metadata(payload_json: dict[str, Any], entity: dict[str, Any]) -> dict[str, Any]:
    if isinstance(entity.get("custom_metadata"), dict):
        return entity["custom_metadata"]
    if isinstance(entity.get("metadata"), dict):
        return entity["metadata"]
    if isinstance(entity.get("callback_info"), dict):
        return entity["callback_info"]
    if isinstance(entity.get("callback_info"), str) and entity["callback_info"].strip():
        return {"checkout_session_id": entity["callback_info"].strip()}

    data = payload_json.get("data")
    if isinstance(data, dict):
        if isinstance(data.get("custom_metadata"), dict):
            return data["custom_metadata"]
        if isinstance(data.get("metadata"), dict):
            return data["metadata"]
        if isinstance(data.get("callback_info"), dict):
            return data["callback_info"]
        if isinstance(data.get("callback_info"), str) and data["callback_info"].strip():
            return {"checkout_session_id": data["callback_info"].strip()}

    if isinstance(payload_json.get("custom_metadata"), dict):
        return payload_json["custom_metadata"]
    if isinstance(payload_json.get("metadata"), dict):
        return payload_json["metadata"]
    if isinstance(payload_json.get("callback_info"), dict):
        return payload_json["callback_info"]
    if isinstance(payload_json.get("callback_info"), str) and payload_json["callback_info"].strip():
        return {"checkout_session_id": payload_json["callback_info"].strip()}
    return {}


def _extract_transaction_reference(payload_json: dict[str, Any], entity: dict[str, Any]) -> str | None:
    for candidate in (
        entity.get("reference"),
        entity.get("order_id"),
        payload_json.get("reference"),
        payload_json.get("order_id"),
    ):
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip()
        if candidate is not None and str(candidate).strip():
            return str(candidate).strip()
    return None


def _extract_transaction_id(payload_json: dict[str, Any], entity: dict[str, Any]) -> str | None:
    for candidate in (
        entity.get("id"),
        entity.get("transaction_id"),
        payload_json.get("id"),
        payload_json.get("transaction_id"),
    ):
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip()
        if candidate is not None and str(candidate).strip():
            return str(candidate).strip()
    return None


def _extract_payment_url(payload_json: dict[str, Any]) -> str | None:
    for candidate in (
        payload_json.get("urlPay"),
        payload_json.get("payment_url"),
        payload_json.get("paymentUrl"),
        payload_json.get("url"),
    ):
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip()

    data = payload_json.get("data")
    if isinstance(data, dict):
        for candidate in (data.get("urlPay"), data.get("payment_url"), data.get("paymentUrl"), data.get("url")):
            if isinstance(candidate, str) and candidate.strip():
                return candidate.strip()
    return None


def _extract_transaction_amount(payload_json: dict[str, Any], entity: dict[str, Any]) -> int | None:
    for candidate in (
        entity.get("amount"),
        entity.get("total_amount"),
        payload_json.get("amount"),
        payload_json.get("total_amount"),
    ):
        if candidate is None:
            continue
        try:
            return int(candidate)
        except (TypeError, ValueError):
            continue
    return None


def _extract_transaction_currency(payload_json: dict[str, Any], entity: dict[str, Any]) -> str | None:
    for candidate in (
        entity.get("currency"),
        entity.get("currency_iso"),
        payload_json.get("currency"),
        payload_json.get("currency_iso"),
    ):
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip().upper()
        if isinstance(candidate, dict):
            iso = candidate.get("iso")
            if isinstance(iso, str) and iso.strip():
                return iso.strip().upper()
    return None


def _extract_transaction_shop_id(payload_json: dict[str, Any], entity: dict[str, Any]) -> str | None:
    for candidate in (
        entity.get("shop"),
        entity.get("shop_id"),
        payload_json.get("shop"),
        payload_json.get("shop_id"),
    ):
        if candidate is not None and str(candidate).strip():
            return str(candidate).strip()
    return None


def _extract_transaction_status(payload_json: dict[str, Any], entity: dict[str, Any]) -> str | None:
    for candidate in (
        entity.get("status"),
        payload_json.get("status"),
        payload_json.get("state"),
    ):
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip()

    data = payload_json.get("data")
    if isinstance(data, dict):
        for candidate in (data.get("status"), data.get("state")):
            if isinstance(candidate, str) and candidate.strip():
                return candidate.strip()
    return None


def _is_approved_status(value: str | None) -> bool:
    normalized = str(value or "").strip().lower()
    return normalized in {"approved", "success", "succeeded", "paid", "completed", "confirmed"}


def describe_effective_subscription(
    subscription: PlanSubscription,
    *,
    settings: Settings | None = None,
    now: datetime | None = None,
) -> tuple[str, datetime | None, bool]:
    current_settings = settings or get_settings()
    current_now = now or _utc_now()

    ends_at = _normalize_db_datetime(subscription.ends_at)

    if subscription.plan_code == "standard":
        return "active", None, False
    if subscription.status != "active":
        return subscription.status, None, False
    if ends_at is None or ends_at > current_now:
        return "active", None, False

    grace_until = ends_at + timedelta(days=current_settings.billing_grace_period_days)
    if grace_until > current_now:
        return "grace_period", grace_until, True
    return subscription.status, grace_until, False


def _describe_subscription_lifecycle_state(
    subscription: PlanSubscription,
    *,
    settings: Settings | None = None,
    now: datetime | None = None,
) -> str:
    if normalize_plan_code(subscription.plan_code) == "standard":
        return "standard"

    effective_status, _, _ = describe_effective_subscription(subscription, settings=settings, now=now)
    _, _, cancel_at_period_end = _extract_subscription_cancel_state(subscription)

    if effective_status == "active" and cancel_at_period_end:
        return "pending_cancellation"
    return effective_status


def _extract_subscription_cancel_state(subscription: PlanSubscription) -> tuple[datetime | None, datetime | None, bool]:
    metadata = subscription.metadata_json if isinstance(subscription.metadata_json, dict) else {}
    cancel_requested_at = _coerce_datetime(metadata.get("cancel_requested_at"))
    canceled_at = _coerce_datetime(metadata.get("canceled_at"))
    cancel_at_period_end = bool(metadata.get("cancel_at_period_end", False))

    if cancel_requested_at is None and cancel_at_period_end:
        cancel_requested_at = _normalize_db_datetime(subscription.updated_at)
    if canceled_at is None and subscription.status == "canceled":
        canceled_at = _normalize_db_datetime(subscription.ends_at) or _normalize_db_datetime(subscription.updated_at)

    return cancel_requested_at, canceled_at, cancel_at_period_end


def _extract_subscription_analysis_quota(subscription: PlanSubscription) -> tuple[int | None, int | None, int | None]:
    if normalize_plan_code(subscription.plan_code) != "standard":
        return None, None, None

    quota_json = dict(subscription.quota_json or {})
    analysis_quota = _coerce_non_negative_int(quota_json.get("analysis_quota"), STANDARD_FREE_ANALYSIS_QUOTA)
    analysis_used = _coerce_non_negative_int(quota_json.get("analysis_used"), 0)
    analysis_remaining = max(analysis_quota - analysis_used, 0)
    return analysis_quota, analysis_used, analysis_remaining


async def resolve_effective_subscription(
    db: AsyncSession,
    *,
    profile_id: str,
    settings: Settings | None = None,
) -> PlanSubscription:
    current_settings = settings or get_settings()
    now = _utc_now()

    active = await db.scalar(
        select(PlanSubscription)
        .where(
            PlanSubscription.user_profile_id == profile_id,
            PlanSubscription.status == "active",
        )
        .order_by(PlanSubscription.starts_at.desc(), PlanSubscription.created_at.desc())
    )
    active_ends_at = _normalize_db_datetime(active.ends_at) if active is not None else None
    if active is not None and (active_ends_at is None or active_ends_at > now):
        if normalize_plan_code(active.plan_code) == "standard" and await _sync_standard_quota_metadata(db, subscription=active):
            await db.commit()
        return active

    if active is not None and active_ends_at is not None:
        grace_until = active_ends_at + timedelta(days=current_settings.billing_grace_period_days)
        if grace_until > now:
            if normalize_plan_code(active.plan_code) == "standard" and await _sync_standard_quota_metadata(db, subscription=active):
                await db.commit()
            return active

        locked_subscription = await db.scalar(
            select(PlanSubscription)
            .where(PlanSubscription.id == active.id)
            .with_for_update()
        )
        if locked_subscription is not None and locked_subscription.status == "active":
            locked_subscription.status = "canceled"
            locked_subscription.metadata_json = {
                **(locked_subscription.metadata_json or {}),
                "canceled_at": _utc_now().isoformat(),
            }
            await db.commit()

    standard = await db.scalar(
        select(PlanSubscription)
        .where(
            PlanSubscription.user_profile_id == profile_id,
            PlanSubscription.plan_code == "standard",
        )
        .order_by(PlanSubscription.starts_at.desc(), PlanSubscription.created_at.desc())
    )
    if standard is not None:
        mutated = await _sync_standard_quota_metadata(db, subscription=standard)
        if standard.status != "active" or standard.ends_at is not None:
            standard.status = "active"
            standard.ends_at = None
            standard.provider = standard.provider or "system"
            standard.metadata_json = {**(standard.metadata_json or {}), "source": "billing_default"}
            mutated = True
        if mutated:
            await db.commit()
        return standard

    standard_quota = _build_standard_quota_json(used_count=0)
    standard = PlanSubscription(
        user_profile_id=profile_id,
        plan_code="standard",
        status="active",
        provider="system",
        quota_json=standard_quota,
        metadata_json={"source": "billing_default"},
    )
    db.add(standard)
    await db.commit()
    await db.refresh(standard)
    return standard


class BillingServiceError(Exception):
    def __init__(self, status_code: int, error: str, detail: str | None = None):
        super().__init__(detail or error)
        self.status_code = status_code
        self.error = error
        self.detail = detail or error


@dataclass(slots=True)
class CheckoutLaunch:
    checkout_session: BillingCheckoutSession
    payment_url: str
    target_plan: PlanDefinition


@dataclass(slots=True)
class BillingSubscriptionSnapshot:
    plan_code: str
    status: str
    lifecycle_state: str
    starts_at: datetime | None
    ends_at: datetime | None
    grace_until: datetime | None
    is_in_grace_period: bool
    provider: str | None
    cancel_requested_at: datetime | None
    canceled_at: datetime | None
    cancel_at_period_end: bool
    analysis_quota: int | None
    analysis_used: int | None
    analysis_remaining: int | None


@dataclass(slots=True)
class BillingStatusSnapshot:
    current_plan: str
    current_plan_label: str
    current_subscription: BillingSubscriptionSnapshot
    available_plans: list[PlanDefinition]
    checkout_session: BillingCheckoutSession | None


@dataclass(slots=True)
class AnalysisQuotaReservation:
    analysis_quota: int
    analysis_used: int

    @property
    def analysis_remaining(self) -> int:
        return max(self.analysis_quota - self.analysis_used, 0)


@dataclass(slots=True)
class FeexPayTransactionCreateResult:
    transaction_id: str | None
    reference: str | None
    order_id: str | None
    status: str | None
    callback_url: str | None
    payment_url: str | None
    payload: dict[str, Any]


@dataclass(slots=True)
class FeexPayPaymentLinkResult:
    token: str | None
    url: str
    payload: dict[str, Any]


class FeexPayClient:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()

    def _require_secret(self) -> str:
        secret = self.settings.feexpay_api_key_value
        if not secret:
            raise BillingServiceError(503, "billing_provider_unavailable", "Le service de paiement est indisponible.")
        return secret

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._require_secret()}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    async def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        *,
        authenticated: bool = True,
    ) -> dict[str, Any]:
        url = f"{self.settings.feexpay_api_base_url_value}{path}"
        headers = self._headers() if authenticated else {"Accept": "application/json"}
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.request(method, url, headers=headers, json=payload)
        except httpx.HTTPError as exc:  # pragma: no cover - network dependent
            raise BillingServiceError(503, "billing_provider_unreachable", "Impossible de joindre le provider de paiement.") from exc

        if response.status_code >= 400:
            detail = f"HTTP {response.status_code}"
            try:
                data = response.json()
            except ValueError:
                data = None
            if isinstance(data, dict):
                detail = str(data.get("message") or data.get("error") or detail)
            raise BillingServiceError(503, "billing_provider_rejected", detail)

        try:
            data = response.json()
        except ValueError as exc:
            raise BillingServiceError(503, "billing_provider_invalid_response", "Reponse paiement invalide.") from exc
        return _normalize_json_payload(data)

    async def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._request("POST", path, payload)

    async def _get(self, path: str, *, authenticated: bool = True) -> dict[str, Any]:
        return await self._request("GET", path, authenticated=authenticated)

    def verify_webhook_signature(self, *, payload: bytes, signature_header: str | None) -> None:  # noqa: ARG002
        expected_secret = self.settings.feexpay_webhook_secret_value
        if not expected_secret:
            raise BillingServiceError(503, "billing_provider_unavailable", "Le service de paiement est indisponible.")

        provided_secret = str(signature_header or "").strip()
        if not provided_secret or not secrets.compare_digest(provided_secret, expected_secret.strip()):
            raise BillingServiceError(403, "billing_webhook_unauthorized", "Webhook paiement non autorise.")

    async def create_checkout(
        self,
        *,
        plan: PlanDefinition,
        checkout_session: BillingCheckoutSession,
        profile: UserProfile,
        callback_url: str,
        callback_error_url: str,
    ) -> FeexPayTransactionCreateResult:
        payload = {
            "shop": self.settings.feexpay_shop_id_value,
            "amount": _minor_to_display_amount(checkout_session.amount_minor),
            "description": f"Abonnement BRVM Insight {plan.label}",
            "paymentMethod": self.settings.feexpay_payment_method_value,
            "range": self.settings.feexpay_payment_range_value,
            "expireIn": max((self.settings.feexpay_checkout_expire_in_seconds_value + 59) // 60, 1),
            "callback_url": callback_url,
            "callback_error": callback_error_url,
        }
        data = await self._post("/api/feexlink/api-create", payload)
        payment_url = _extract_payment_url(data)
        if not payment_url:
            raise BillingServiceError(503, "billing_provider_invalid_response", "Lien de paiement indisponible.")

        return FeexPayTransactionCreateResult(
            transaction_id=str(data.get("id") or data.get("transaction_id") or "").strip() or None,
            reference=str(data.get("reference") or "").strip() or None,
            order_id=str(data.get("order_id") or "").strip() or None,
            status=str(data.get("status") or "").strip() or None,
            callback_url=str(data.get("callback_url") or callback_url).strip() or callback_url,
            payment_url=payment_url,
            payload=data,
        )

    async def create_transaction(
        self,
        *,
        plan: PlanDefinition,
        checkout_session: BillingCheckoutSession,
        profile: UserProfile,
        callback_url: str,
    ) -> FeexPayTransactionCreateResult:
        return await self.create_checkout(
            plan=plan,
            checkout_session=checkout_session,
            profile=profile,
            callback_url=callback_url,
            callback_error_url=callback_url,
        )

    async def fetch_transaction_status(self, *, reference: str) -> dict[str, Any]:
        return await self._get(f"/api/transactions/public/single/status/{quote(reference, safe='')}", authenticated=False)


class BillingService:
    def __init__(self, settings: Settings | None = None, provider_client: FeexPayClient | None = None):
        self.settings = settings or get_settings()
        self.provider_client = provider_client or FeexPayClient(self.settings)

    def _billing_base_url(self) -> str:
        public_base = self.settings.app_public_base_url or f"http://localhost:{self.settings.frontend_port}"
        return public_base.rstrip("/")

    def _checkout_callback_url(self, checkout_session_id: str) -> str:
        return f"{self._billing_base_url()}/app/parametres?checkout={quote(checkout_session_id, safe='')}"

    def _build_checkout_reference(self, *, profile_id: str, plan_code: str) -> str:
        digest = hashlib.sha1(f"{profile_id}:{plan_code}:{_utc_now().isoformat()}".encode("utf-8")).hexdigest()[:12]
        return f"brvm-{plan_code}-{digest}"

    async def get_billing_status(self, db: AsyncSession, *, profile_id: str) -> BillingStatusSnapshot:
        subscription = await resolve_effective_subscription(db, profile_id=profile_id, settings=self.settings)
        checkout = await db.scalar(
            select(BillingCheckoutSession)
            .where(BillingCheckoutSession.user_profile_id == profile_id)
            .order_by(BillingCheckoutSession.created_at.desc())
        )
        current_plan = normalize_plan_code(subscription.plan_code)
        current_plan_definition = get_plan_definition(current_plan)
        effective_status, grace_until, is_in_grace_period = describe_effective_subscription(
            subscription,
            settings=self.settings,
        )
        lifecycle_state = _describe_subscription_lifecycle_state(subscription, settings=self.settings)
        cancel_requested_at, canceled_at, cancel_at_period_end = _extract_subscription_cancel_state(subscription)
        analysis_quota, analysis_used, analysis_remaining = _extract_subscription_analysis_quota(subscription)
        return BillingStatusSnapshot(
            current_plan=current_plan,
            current_plan_label=current_plan_definition.label,
            current_subscription=BillingSubscriptionSnapshot(
                plan_code=current_plan,
                status=effective_status,
                lifecycle_state=lifecycle_state,
                starts_at=subscription.starts_at,
                ends_at=subscription.ends_at,
                grace_until=grace_until,
                is_in_grace_period=is_in_grace_period,
                provider=subscription.provider,
                cancel_requested_at=cancel_requested_at,
                canceled_at=canceled_at,
                cancel_at_period_end=cancel_at_period_end,
                analysis_quota=analysis_quota,
                analysis_used=analysis_used,
                analysis_remaining=analysis_remaining,
            ),
            available_plans=list_plan_definitions(),
            checkout_session=checkout,
        )

    async def _get_active_paid_subscription(self, db: AsyncSession, *, profile_id: str) -> PlanSubscription | None:
        return await db.scalar(
            select(PlanSubscription)
            .where(
                PlanSubscription.user_profile_id == profile_id,
                PlanSubscription.status == "active",
                PlanSubscription.plan_code != "standard",
            )
            .order_by(PlanSubscription.starts_at.desc(), PlanSubscription.created_at.desc())
        )

    async def cancel_subscription(
        self,
        db: AsyncSession,
        *,
        profile_id: str,
        cancel_at_period_end: bool = True,
    ) -> BillingStatusSnapshot:
        subscription = await self._get_active_paid_subscription(db, profile_id=profile_id)
        if subscription is None:
            raise BillingServiceError(
                409,
                "billing_subscription_not_cancelable",
                "Aucun abonnement payant actif n'est disponible pour une resiliation.",
            )

        locked_subscription = await db.scalar(
            select(PlanSubscription)
            .where(PlanSubscription.id == subscription.id)
            .with_for_update()
        )
        if locked_subscription is None:
            raise BillingServiceError(500, "billing_subscription_sync_failed", "Abonnement introuvable pour la resiliation.")

        now = _utc_now()
        metadata = dict(locked_subscription.metadata_json or {})

        if cancel_at_period_end:
            metadata.update(
                {
                    "cancel_requested_at": now.isoformat(),
                    "cancel_at_period_end": True,
                    "cancellation_mode": "period_end",
                }
            )
            if locked_subscription.ends_at is not None:
                ends_at = _normalize_db_datetime(locked_subscription.ends_at)
                if ends_at is not None:
                    metadata["cancel_effective_at"] = ends_at.isoformat()
            locked_subscription.metadata_json = metadata
            await db.commit()
            return await self.get_billing_status(db, profile_id=profile_id)

        locked_subscription.status = "canceled"
        locked_subscription.ends_at = now
        metadata.update(
            {
                "cancel_requested_at": now.isoformat(),
                "canceled_at": now.isoformat(),
                "cancel_at_period_end": False,
                "cancellation_mode": "immediate",
                "cancel_effective_at": now.isoformat(),
            }
        )
        locked_subscription.metadata_json = metadata
        await db.commit()
        return await self.get_billing_status(db, profile_id=profile_id)

    async def reactivate_subscription(self, db: AsyncSession, *, profile_id: str) -> BillingStatusSnapshot:
        subscription = await self._get_active_paid_subscription(db, profile_id=profile_id)
        if subscription is None:
            raise BillingServiceError(
                409,
                "billing_subscription_not_reactivatable",
                "Aucun abonnement payant actif n'est disponible pour annuler la resiliation.",
            )

        locked_subscription = await db.scalar(
            select(PlanSubscription)
            .where(PlanSubscription.id == subscription.id)
            .with_for_update()
        )
        if locked_subscription is None:
            raise BillingServiceError(500, "billing_subscription_sync_failed", "Abonnement introuvable pour la resiliation.")

        metadata = dict(locked_subscription.metadata_json or {})
        if not metadata.get("cancel_at_period_end"):
            return await self.get_billing_status(db, profile_id=profile_id)

        for key in ("cancel_requested_at", "cancel_at_period_end", "cancel_effective_at", "cancellation_mode"):
            metadata.pop(key, None)
        locked_subscription.metadata_json = metadata or None
        await db.commit()
        return await self.get_billing_status(db, profile_id=profile_id)

    async def reserve_free_analysis_quota(
        self,
        db: AsyncSession,
        *,
        profile_id: str,
        plan_code: str,
    ) -> AnalysisQuotaReservation | None:
        if normalize_plan_code(plan_code) != "standard":
            return None

        subscription = await resolve_effective_subscription(db, profile_id=profile_id, settings=self.settings)
        if normalize_plan_code(subscription.plan_code) != "standard":
            return None

        locked_subscription = await db.scalar(
            select(PlanSubscription)
            .where(PlanSubscription.id == subscription.id)
            .with_for_update()
        )
        if locked_subscription is None:
            raise BillingServiceError(500, "analysis_quota_sync_failed", "Quota gratuite introuvable pour ce compte.")

        quota_json = dict(locked_subscription.quota_json or {})
        analysis_quota = _coerce_non_negative_int(quota_json.get("analysis_quota"), STANDARD_FREE_ANALYSIS_QUOTA)
        analysis_used = _coerce_non_negative_int(quota_json.get("analysis_used"), 0)

        if analysis_used >= analysis_quota:
            raise BillingServiceError(
                403,
                "analysis_quota_exhausted",
                "Vos 3 analyses gratuites sont deja utilisees. Passez au plan Investisseur pour continuer.",
            )

        locked_subscription.quota_json = {
            **quota_json,
            "analysis_quota": STANDARD_FREE_ANALYSIS_QUOTA,
            "analysis_used": analysis_used + 1,
        }
        await db.commit()
        return AnalysisQuotaReservation(analysis_quota=STANDARD_FREE_ANALYSIS_QUOTA, analysis_used=analysis_used + 1)

    async def create_checkout(
        self,
        db: AsyncSession,
        *,
        profile_id: str,
        current_plan_code: str,
        target_plan_code: str,
    ) -> CheckoutLaunch:
        try:
            target_plan = get_plan_definition(target_plan_code)
        except KeyError as exc:
            raise BillingServiceError(400, "billing_plan_unavailable", "Plan indisponible pour la souscription en ligne.") from exc

        if not target_plan.checkout_enabled:
            if target_plan.contact_only:
                raise BillingServiceError(
                    409,
                    "billing_contact_required",
                    "Ce plan n'est pas encore disponible en souscription autonome. Contactez l'equipe commerciale.",
                )
            raise BillingServiceError(400, "billing_plan_unavailable", "Plan indisponible pour la souscription en ligne.")

        current_plan = normalize_plan_code(current_plan_code)
        if current_plan == target_plan.code:
            raise BillingServiceError(409, "billing_plan_already_active", "Ce plan est deja actif sur votre compte.")

        profile = await db.get(UserProfile, profile_id)
        if profile is None:
            raise BillingServiceError(404, "billing_profile_not_found", "Profil utilisateur introuvable.")

        reusable_checkout = await db.scalar(
            select(BillingCheckoutSession)
            .where(
                BillingCheckoutSession.user_profile_id == profile.id,
                BillingCheckoutSession.target_plan_code == target_plan.code,
                BillingCheckoutSession.status.in_(("created", "pending_payment")),
                or_(BillingCheckoutSession.expires_at.is_(None), BillingCheckoutSession.expires_at > _utc_now()),
            )
            .order_by(BillingCheckoutSession.created_at.desc())
        )
        if reusable_checkout is not None and reusable_checkout.provider_payment_url:
            return CheckoutLaunch(
                checkout_session=reusable_checkout,
                payment_url=reusable_checkout.provider_payment_url,
                target_plan=target_plan,
            )

        reference = self._build_checkout_reference(profile_id=profile.id, plan_code=target_plan.code)
        checkout_session = BillingCheckoutSession(
            user_profile_id=profile.id,
            target_plan_code=target_plan.code,
            provider=DEFAULT_PAYMENT_PROVIDER,
            status="created",
            amount_minor=target_plan.price_minor,
            currency_iso=target_plan.currency_iso,
            external_reference=reference,
            expires_at=_utc_now() + timedelta(hours=24),
            metadata_json={
                "requested_plan_code": target_plan.code,
                "current_plan_code": current_plan,
            },
        )
        db.add(checkout_session)
        await db.flush()

        callback_url = self._checkout_callback_url(checkout_session.id)
        checkout_session.callback_url = callback_url

        transaction = await self.provider_client.create_transaction(
            plan=target_plan,
            checkout_session=checkout_session,
            profile=profile,
            callback_url=callback_url,
        )
        if not transaction.transaction_id:
            raise BillingServiceError(503, "billing_provider_invalid_response", "Transaction paiement invalide.")

        checkout_session.provider_transaction_id = transaction.transaction_id
        checkout_session.provider_transaction_reference = transaction.reference
        checkout_session.provider_status = transaction.status or "pending"
        checkout_session.provider_payment_token = transaction.order_id or transaction.reference
        checkout_session.provider_payment_url = transaction.payment_url or _extract_payment_url(transaction.payload)
        checkout_session.status = "pending_payment"
        checkout_session.metadata_json = {
            **(checkout_session.metadata_json or {}),
            "transaction": transaction.payload,
        }
        if transaction.order_id:
            checkout_session.metadata_json["payment_order_id"] = transaction.order_id
        await db.commit()
        await db.refresh(checkout_session)

        if not checkout_session.provider_payment_url:
            raise BillingServiceError(503, "billing_provider_invalid_response", "Lien de paiement indisponible.")

        return CheckoutLaunch(checkout_session=checkout_session, payment_url=checkout_session.provider_payment_url, target_plan=target_plan)

    async def process_webhook(self, db: AsyncSession, *, request: Request, payload_bytes: bytes) -> BillingWebhookEvent:
        signature_header = next((request.headers.get(header) for header in WEBHOOK_SECRET_HEADER_NAMES if request.headers.get(header)), None)
        self.provider_client.verify_webhook_signature(payload=payload_bytes, signature_header=signature_header)

        payload_sha = hashlib.sha256(payload_bytes).hexdigest()
        existing = await db.scalar(
            select(BillingWebhookEvent).where(
                BillingWebhookEvent.provider.in_(PAYMENT_PROVIDER_ALIASES),
                BillingWebhookEvent.payload_sha256 == payload_sha,
            )
        )
        if existing is not None:
            logger.info("billing_webhook_duplicate", webhook_event_id=existing.id)
            return existing

        try:
            payload_json = json.loads(payload_bytes.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise BillingServiceError(400, "billing_webhook_payload_invalid", "Payload webhook invalide.") from exc

        if not isinstance(payload_json, dict):
            raise BillingServiceError(400, "billing_webhook_payload_invalid", "Payload webhook invalide.")

        event_type = _extract_event_type(payload_json)
        provider_event_id = _extract_provider_event_id(payload_json)
        entity = _extract_transaction_entity(payload_json)
        metadata = _extract_transaction_metadata(payload_json, entity)
        checkout_session_id = str(metadata.get("checkout_session_id") or "").strip() or None
        external_reference = str(metadata.get("external_reference") or "").strip() or None
        provider_transaction_id = str(entity.get("id") or entity.get("transaction_id") or "").strip() or None
        provider_transaction_reference = str(entity.get("reference") or "").strip() or None
        provider_status = _extract_transaction_status(payload_json, entity)

        checkout_session = None
        if checkout_session_id:
            checkout_session = await db.get(BillingCheckoutSession, checkout_session_id)
        if checkout_session is None and provider_transaction_id:
            checkout_session = await db.scalar(
                select(BillingCheckoutSession).where(BillingCheckoutSession.provider_transaction_id == provider_transaction_id)
            )
        if checkout_session is None and provider_transaction_reference:
            checkout_session = await db.scalar(
                select(BillingCheckoutSession).where(BillingCheckoutSession.provider_transaction_reference == provider_transaction_reference)
            )
        if checkout_session is None and external_reference:
            checkout_session = await db.scalar(
                select(BillingCheckoutSession).where(BillingCheckoutSession.external_reference == external_reference)
            )

        if event_type == "transaction.approved" or _is_approved_status(provider_status):
            verification_reference = (
                provider_transaction_reference
                or external_reference
                or provider_transaction_id
                or (checkout_session.provider_transaction_reference if checkout_session else None)
                or (checkout_session.external_reference if checkout_session else None)
            )
            if not verification_reference:
                raise BillingServiceError(409, "billing_payment_not_confirmed", "Reference de paiement introuvable.")

            verified_payload = await self.provider_client.fetch_transaction_status(reference=verification_reference)
            verified_entity = _extract_transaction_entity(verified_payload)
            verified_status = _extract_transaction_status(verified_payload, verified_entity)
            if not _is_approved_status(verified_status):
                raise BillingServiceError(409, "billing_payment_not_confirmed", "Le paiement n'est pas encore confirme.")

            payload_json = verified_payload
            entity = verified_entity or entity
            metadata = _extract_transaction_metadata(payload_json, entity)
            provider_event_id = _extract_provider_event_id(payload_json) or provider_event_id
            provider_transaction_id = _extract_transaction_id(payload_json, entity) or provider_transaction_id
            provider_transaction_reference = _extract_transaction_reference(payload_json, entity) or provider_transaction_reference
            provider_status = verified_status or provider_status
            event_type = _extract_event_type(payload_json) or event_type

        if provider_event_id:
            duplicate_event = await db.scalar(
                select(BillingWebhookEvent).where(
                    BillingWebhookEvent.provider.in_(PAYMENT_PROVIDER_ALIASES),
                    BillingWebhookEvent.provider_event_id == provider_event_id,
                )
            )
            if duplicate_event is not None:
                logger.info("billing_webhook_duplicate_event_id", webhook_event_id=duplicate_event.id)
                return duplicate_event

        webhook_event = BillingWebhookEvent(
            provider=DEFAULT_PAYMENT_PROVIDER,
            provider_event_id=provider_event_id,
            event_type=event_type,
            checkout_session_id=checkout_session.id if checkout_session else None,
            payload_sha256=payload_sha,
            signature_header=signature_header,
            headers_json={key.lower(): value for key, value in request.headers.items()},
            payload_json=payload_json,
            processing_status="received",
        )
        db.add(webhook_event)
        await db.flush()

        try:
            if checkout_session is not None:
                await self._apply_provider_event(
                    db,
                    webhook_event=webhook_event,
                    checkout_session=checkout_session,
                    event_type=event_type,
                    entity=entity,
                )
            webhook_event.processing_status = "processed"
            webhook_event.processed_at = _utc_now()
            await db.commit()
        except Exception as exc:
            webhook_event.processing_status = "failed"
            webhook_event.error_detail = str(exc)
            webhook_event.processed_at = _utc_now()
            await db.commit()
            raise

        return webhook_event

    async def _apply_provider_event(
        self,
        db: AsyncSession,
        *,
        webhook_event: BillingWebhookEvent,
        checkout_session: BillingCheckoutSession,
        event_type: str | None,
        entity: dict[str, Any],
    ) -> None:
        provider_status = str(entity.get("status") or "").strip() or None
        provider_reference = str(entity.get("reference") or "").strip() or None
        checkout_session.provider_status = provider_status
        if provider_reference:
            checkout_session.provider_transaction_reference = provider_reference
        if entity.get("id") is not None:
            checkout_session.provider_transaction_id = str(entity.get("id"))
        checkout_session.metadata_json = {
            **(checkout_session.metadata_json or {}),
            "last_webhook_event_id": webhook_event.provider_event_id,
            "last_webhook_event_type": event_type,
            "last_webhook_received_at": webhook_event.received_at.isoformat() if webhook_event.received_at else None,
        }

        occurred_at = _coerce_datetime(entity.get("updated_at") or entity.get("approved_at") or entity.get("created_at")) or _utc_now()

        if event_type == "transaction.approved" or provider_status == "approved":
            checkout_session.status = "approved"
            checkout_session.approved_at = occurred_at
            await self._activate_paid_subscription(db, checkout_session=checkout_session, approved_at=occurred_at)
            return

        if event_type == "transaction.canceled" or provider_status == "canceled":
            checkout_session.status = "canceled"
            checkout_session.canceled_at = occurred_at
            return

        if provider_status in {"declined", "failed"}:
            checkout_session.status = "failed"
            checkout_session.failed_at = occurred_at
            return

        if provider_status:
            checkout_session.status = "pending_payment"

    async def _activate_paid_subscription(
        self,
        db: AsyncSession,
        *,
        checkout_session: BillingCheckoutSession,
        approved_at: datetime,
    ) -> None:
        profile_id = checkout_session.user_profile_id
        plan_code = normalize_plan_code(checkout_session.target_plan_code)
        provider_reference = checkout_session.provider_transaction_reference or checkout_session.external_reference
        duration_days = self.settings.billing_subscription_period_days

        existing_subscription = None
        if provider_reference:
            existing_subscription = await db.scalar(
                select(PlanSubscription)
                .where(
                    PlanSubscription.user_profile_id == profile_id,
                    _provider_matches_legacy_or_current(PlanSubscription.provider),
                    PlanSubscription.external_reference == provider_reference,
                )
                .order_by(PlanSubscription.created_at.desc())
            )

        if existing_subscription is None and checkout_session.provider_transaction_id:
            paid_rows = (
                await db.scalars(
                    select(PlanSubscription).where(
                        PlanSubscription.user_profile_id == profile_id,
                        _provider_matches_legacy_or_current(PlanSubscription.provider),
                    )
                )
            ).all()
            for candidate in paid_rows:
                metadata = candidate.metadata_json or {}
                if metadata.get("provider_transaction_id") == checkout_session.provider_transaction_id:
                    existing_subscription = candidate
                    break

        if existing_subscription is None:
            target_subscription = PlanSubscription(
                user_profile_id=profile_id,
                plan_code=plan_code,
                status="active",
                starts_at=approved_at,
                ends_at=approved_at + timedelta(days=duration_days),
                provider=DEFAULT_PAYMENT_PROVIDER,
                external_reference=provider_reference,
                quota_json={
                    "billing_period_days": duration_days,
                    "grace_period_days": self.settings.billing_grace_period_days,
                },
                metadata_json={
                    "checkout_session_id": checkout_session.id,
                    "provider_transaction_id": checkout_session.provider_transaction_id,
                    "provider_status": checkout_session.provider_status,
                },
            )
            db.add(target_subscription)
            await db.flush()
        else:
            target_subscription = existing_subscription
            target_subscription.plan_code = plan_code
            target_subscription.status = "active"
            target_subscription.starts_at = approved_at
            target_subscription.ends_at = approved_at + timedelta(days=duration_days)
            target_subscription.provider = DEFAULT_PAYMENT_PROVIDER
            target_subscription.external_reference = provider_reference
            target_subscription.quota_json = {
                "billing_period_days": duration_days,
                "grace_period_days": self.settings.billing_grace_period_days,
            }
            target_subscription.metadata_json = {
                **(target_subscription.metadata_json or {}),
                "checkout_session_id": checkout_session.id,
                "provider_transaction_id": checkout_session.provider_transaction_id,
                "provider_status": checkout_session.provider_status,
            }

        active_rows = (
            await db.scalars(
                select(PlanSubscription).where(
                    PlanSubscription.user_profile_id == profile_id,
                    PlanSubscription.status == "active",
                )
            )
        ).all()
        for row in active_rows:
            if row.id == target_subscription.id:
                continue
            row.status = "replaced"
            row.ends_at = approved_at


def get_billing_service() -> BillingService:
    return BillingService()
