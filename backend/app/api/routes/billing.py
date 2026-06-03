from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.billing_schemas import (
    BillingCheckoutRequest,
    BillingCheckoutResponse,
    BillingCheckoutSessionResponse,
    BillingPlanResponse,
    BillingStatusResponse,
    BillingSubscriptionCancelRequest,
    BillingSubscriptionResponse,
)
from app.api.rate_limit import enforce_rate_limit
from app.api.schemas import APIMessage
from app.auth.deps import require_endpoint_access
from app.auth.service import AuthenticatedUser
from app.billing.service import BillingService, BillingServiceError, get_billing_service
from app.db.models import BillingCheckoutSession
from app.db.session import get_db_session

router = APIRouter(prefix="/api/v1/billing", tags=["billing"])


def _to_http_exception(exc: BillingServiceError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail={"error": exc.error, "message": exc.detail})


def _serialize_plan(code: str, label: str, description: str, price_minor: int, currency_iso: str, checkout_enabled: bool, contact_only: bool) -> BillingPlanResponse:
    return BillingPlanResponse(
        code=code,
        label=label,
        description=description,
        price_minor=price_minor,
        currency_iso=currency_iso,
        checkout_enabled=checkout_enabled,
        contact_only=contact_only,
    )


def _serialize_checkout_session(checkout: BillingCheckoutSession) -> BillingCheckoutSessionResponse:
    return BillingCheckoutSessionResponse(
        id=checkout.id,
        target_plan_code=checkout.target_plan_code,
        status=checkout.status,
        amount_minor=checkout.amount_minor,
        currency_iso=checkout.currency_iso,
        payment_url=checkout.provider_payment_url,
        expires_at=checkout.expires_at,
        created_at=checkout.created_at,
        approved_at=checkout.approved_at,
    )


def _serialize_status(snapshot) -> BillingStatusResponse:
    return BillingStatusResponse(
        current_plan=snapshot.current_plan,
        current_plan_label=snapshot.current_plan_label,
        current_subscription=BillingSubscriptionResponse(
            plan_code=snapshot.current_subscription.plan_code,
            status=snapshot.current_subscription.status,
            lifecycle_state=snapshot.current_subscription.lifecycle_state,
            starts_at=snapshot.current_subscription.starts_at,
            ends_at=snapshot.current_subscription.ends_at,
            grace_until=snapshot.current_subscription.grace_until,
            is_in_grace_period=snapshot.current_subscription.is_in_grace_period,
            provider=snapshot.current_subscription.provider,
            cancel_requested_at=snapshot.current_subscription.cancel_requested_at,
            canceled_at=snapshot.current_subscription.canceled_at,
            cancel_at_period_end=snapshot.current_subscription.cancel_at_period_end,
            analysis_quota=snapshot.current_subscription.analysis_quota,
            analysis_used=snapshot.current_subscription.analysis_used,
            analysis_remaining=snapshot.current_subscription.analysis_remaining,
        ),
        available_plans=[
            _serialize_plan(
                plan.code,
                plan.label,
                plan.description,
                plan.price_minor,
                plan.currency_iso,
                plan.checkout_enabled,
                plan.contact_only,
            )
            for plan in snapshot.available_plans
        ],
        checkout_session=_serialize_checkout_session(snapshot.checkout_session) if snapshot.checkout_session else None,
    )


@router.get("/me", response_model=BillingStatusResponse)
async def get_billing_status(
    request: Request,
    auth: AuthenticatedUser = Depends(require_endpoint_access("billing.status")),
    db: AsyncSession = Depends(get_db_session),
    billing_service: BillingService = Depends(get_billing_service),
) -> BillingStatusResponse:
    enforce_rate_limit(request, scope="billing_status", limit=120, window_seconds=60)
    snapshot = await billing_service.get_billing_status(db, profile_id=auth.profile.id)
    return _serialize_status(snapshot)


@router.post("/checkout", response_model=BillingCheckoutResponse, status_code=status.HTTP_201_CREATED)
async def create_checkout(
    request: Request,
    payload: BillingCheckoutRequest,
    auth: AuthenticatedUser = Depends(require_endpoint_access("billing.checkout")),
    db: AsyncSession = Depends(get_db_session),
    billing_service: BillingService = Depends(get_billing_service),
) -> BillingCheckoutResponse:
    enforce_rate_limit(request, scope="billing_checkout", limit=20, window_seconds=60)
    try:
        launch = await billing_service.create_checkout(
            db,
            profile_id=auth.profile.id,
            current_plan_code=auth.plan_code,
            target_plan_code=payload.plan_code,
        )
    except BillingServiceError as exc:
        raise _to_http_exception(exc) from exc

    return BillingCheckoutResponse(
        message="billing_checkout_created",
        payment_url=launch.payment_url,
        target_plan=_serialize_plan(
            launch.target_plan.code,
            launch.target_plan.label,
            launch.target_plan.description,
            launch.target_plan.price_minor,
            launch.target_plan.currency_iso,
            launch.target_plan.checkout_enabled,
            launch.target_plan.contact_only,
        ),
        checkout_session=_serialize_checkout_session(launch.checkout_session),
    )


@router.post("/subscription/cancel", response_model=BillingStatusResponse)
async def cancel_subscription(
    request: Request,
    payload: BillingSubscriptionCancelRequest,
    auth: AuthenticatedUser = Depends(require_endpoint_access("billing.subscription.cancel")),
    db: AsyncSession = Depends(get_db_session),
    billing_service: BillingService = Depends(get_billing_service),
) -> BillingStatusResponse:
    enforce_rate_limit(request, scope="billing_subscription_cancel", limit=20, window_seconds=60)
    try:
        snapshot = await billing_service.cancel_subscription(
            db,
            profile_id=auth.profile.id,
            cancel_at_period_end=payload.cancel_at_period_end,
        )
    except BillingServiceError as exc:
        raise _to_http_exception(exc) from exc
    return _serialize_status(snapshot)


@router.post("/subscription/reactivate", response_model=BillingStatusResponse)
async def reactivate_subscription(
    request: Request,
    auth: AuthenticatedUser = Depends(require_endpoint_access("billing.subscription.reactivate")),
    db: AsyncSession = Depends(get_db_session),
    billing_service: BillingService = Depends(get_billing_service),
) -> BillingStatusResponse:
    enforce_rate_limit(request, scope="billing_subscription_reactivate", limit=20, window_seconds=60)
    try:
        snapshot = await billing_service.reactivate_subscription(db, profile_id=auth.profile.id)
    except BillingServiceError as exc:
        raise _to_http_exception(exc) from exc
    return _serialize_status(snapshot)


@router.post("/webhooks/feexpay", response_model=APIMessage)
@router.post("/webhooks/fedapay", response_model=APIMessage)
async def handle_feexpay_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db_session),
    billing_service: BillingService = Depends(get_billing_service),
) -> APIMessage:
    payload_bytes = await request.body()
    try:
        await billing_service.process_webhook(db, request=request, payload_bytes=payload_bytes)
    except BillingServiceError as exc:
        raise _to_http_exception(exc) from exc
    return APIMessage(message="billing_webhook_processed", detail="Webhook paiement traite.")
