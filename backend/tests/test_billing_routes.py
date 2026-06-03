from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.auth.service import AuthService, SupabaseUserIdentity, get_auth_service
from app.billing.service import (
    BillingService,
    FeexPayClient,
    FeexPayTransactionCreateResult,
    get_billing_service,
)
from app.core.config import Settings
from app.db.base import Base
from app.db.models import BillingWebhookEvent, PlanSubscription
from app.db.session import get_db_session
from app.main import create_app


async def _create_schema(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw["bind"]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


class _StubSupabaseClient:
    async def sign_up(self, *, email: str, password: str, full_name: str) -> tuple[SupabaseUserIdentity, bool]:  # noqa: ARG002
        return (
            SupabaseUserIdentity(
                id=f"signup-{email}",
                email=email,
                full_name=full_name,
                avatar_url=None,
                email_verified_at=datetime.now(timezone.utc),
            ),
            True,
        )

    async def sign_in_password(self, *, email: str, password: str) -> SupabaseUserIdentity:  # noqa: ARG002
        return SupabaseUserIdentity(
            id=f"login-{email}",
            email=email,
            full_name="Awa Diop",
            avatar_url=None,
            email_verified_at=datetime.now(timezone.utc),
        )

    async def request_password_reset(self, *, email: str, redirect_to: str | None) -> None:  # noqa: ARG002
        return None


class _StubFeexPayClient:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.verifier = FeexPayClient(settings)

    async def create_transaction(self, *, plan, checkout_session, profile, callback_url):  # noqa: ANN001
        return FeexPayTransactionCreateResult(
            transaction_id="txn_test_001",
            reference="ref_test_001",
            order_id="order_test_001",
            status="pending",
            callback_url=callback_url,
            payment_url="https://sandbox-checkout.example/pay/txn_test_001",
            payload={
                "id": "txn_test_001",
                "reference": "ref_test_001",
                "status": "pending",
                "callback_url": callback_url,
                "urlPay": "https://sandbox-checkout.example/pay/txn_test_001",
                "custom_metadata": {
                    "checkout_session_id": checkout_session.id,
                    "profile_id": profile.id,
                    "target_plan_code": plan.code,
                },
            },
        )

    async def fetch_transaction_status(self, *, reference: str):
        return {
            "id": "txn_test_001",
            "reference": reference,
            "status": "approved",
            "custom_metadata": {
                "checkout_session_id": "stub-checkout-id",
            },
        }

    def verify_webhook_signature(self, *, payload: bytes, signature_header: str | None):
        return self.verifier.verify_webhook_signature(payload=payload, signature_header=signature_header)


def _build_client(sqlite_async_session_factory, tmp_path: Path) -> tuple[TestClient, Settings]:
    settings = Settings(
        app_env="test",
        external_configuration_path=str(tmp_path / "missing_Configuration.txt"),
        market_schedule_path=str(tmp_path / "missing_market_calendar.json"),
        app_session_cookie_secure=False,
        feexpay_api_key="feexpay-secret",
        feexpay_webhook_secret="feexpay-webhook-secret",
        feexpay_shop_id="shop-test-001",
    )
    auth_service = AuthService(settings=settings, supabase_client=_StubSupabaseClient())
    billing_service = BillingService(settings=settings, provider_client=_StubFeexPayClient(settings))
    app = create_app()

    async def _override_db():
        async with sqlite_async_session_factory() as session:
            yield session

    app.dependency_overrides[get_db_session] = _override_db
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    app.dependency_overrides[get_billing_service] = lambda: billing_service
    return TestClient(app), settings


def _login(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "awa@example.com",
            "password": "password123",
        },
    )
    assert response.status_code == 200


def _feexpay_signature(settings: Settings, payload_bytes: bytes) -> str:
    return settings.feexpay_webhook_secret_value


async def _approve_investisseur_subscription(client: TestClient, settings: Settings) -> str:
    checkout_response = client.post(
        "/api/v1/billing/checkout",
        json={"plan_code": "investisseur"},
    )
    assert checkout_response.status_code == 201
    checkout_id = checkout_response.json()["checkout_session"]["id"]

    payload = {
        "id": "evt_test_approved_001",
        "name": "transaction.approved",
        "entity": {
            "id": "txn_test_001",
            "reference": "ref_test_001",
            "status": "approved",
            "approved_at": "2026-04-27T10:00:00+00:00",
            "custom_metadata": {
                "checkout_session_id": checkout_id,
                "target_plan_code": "investisseur",
            },
        },
    }
    payload_bytes = json.dumps(payload).encode("utf-8")
    signature = _feexpay_signature(settings, payload_bytes)

    webhook_response = client.post(
        "/api/v1/billing/webhooks/feexpay",
        content=payload_bytes,
        headers={
            "content-type": "application/json",
            "x-feexpay-webhook-secret": signature,
        },
    )
    assert webhook_response.status_code == 200
    return checkout_id


async def test_billing_checkout_creates_pending_payment_session(sqlite_async_session_factory, tmp_path: Path) -> None:
    await _create_schema(sqlite_async_session_factory)

    with _build_client(sqlite_async_session_factory, tmp_path)[0] as client:
        _login(client)

        initial_status = client.get("/api/v1/billing/me")
        assert initial_status.status_code == 200
        assert initial_status.json()["current_plan"] == "standard"
        assert initial_status.json()["current_subscription"]["analysis_quota"] == 3
        assert initial_status.json()["current_subscription"]["analysis_used"] == 0
        assert initial_status.json()["current_subscription"]["analysis_remaining"] == 3

        response = client.post(
            "/api/v1/billing/checkout",
            json={"plan_code": "investisseur"},
        )
        assert response.status_code == 201
        payload = response.json()
        assert payload["message"] == "billing_checkout_created"
        assert payload["payment_url"] == "https://sandbox-checkout.example/pay/txn_test_001"
        assert payload["target_plan"]["code"] == "investisseur"
        assert payload["checkout_session"]["status"] == "pending_payment"

        repeated = client.post(
            "/api/v1/billing/checkout",
            json={"plan_code": "investisseur"},
        )
        assert repeated.status_code == 201
        assert repeated.json()["checkout_session"]["id"] == payload["checkout_session"]["id"]

        status_response = client.get("/api/v1/billing/me")
        assert status_response.status_code == 200
        assert status_response.json()["current_plan"] == "standard"
        assert status_response.json()["checkout_session"]["status"] == "pending_payment"


async def test_billing_checkout_rejects_contact_only_plan(sqlite_async_session_factory, tmp_path: Path) -> None:
    await _create_schema(sqlite_async_session_factory)

    with _build_client(sqlite_async_session_factory, tmp_path)[0] as client:
        _login(client)
        response = client.post(
            "/api/v1/billing/checkout",
            json={"plan_code": "pro"},
        )

    assert response.status_code == 409
    payload = response.json()
    assert payload["detail"]["error"] == "billing_contact_required"


async def test_feexpay_webhook_activates_subscription_and_updates_auth_session(sqlite_async_session_factory, tmp_path: Path) -> None:
    await _create_schema(sqlite_async_session_factory)

    client, settings = _build_client(sqlite_async_session_factory, tmp_path)
    with client:
        _login(client)

        checkout_response = client.post(
            "/api/v1/billing/checkout",
            json={"plan_code": "investisseur"},
        )
        assert checkout_response.status_code == 201
        checkout_payload = checkout_response.json()
        checkout_id = checkout_payload["checkout_session"]["id"]

        payload = {
            "id": "evt_test_approved_001",
            "name": "transaction.approved",
            "entity": {
                "id": "txn_test_001",
                "reference": "ref_test_001",
                "status": "approved",
                "approved_at": "2026-04-27T10:00:00+00:00",
                "custom_metadata": {
                    "checkout_session_id": checkout_id,
                    "target_plan_code": "investisseur",
                },
            },
        }
        payload_bytes = json.dumps(payload).encode("utf-8")
        signature = _feexpay_signature(settings, payload_bytes)

        webhook_response = client.post(
            "/api/v1/billing/webhooks/feexpay",
            content=payload_bytes,
            headers={
                "content-type": "application/json",
                "x-feexpay-webhook-secret": signature,
            },
        )
        assert webhook_response.status_code == 200

        duplicate_response = client.post(
            "/api/v1/billing/webhooks/feexpay",
            content=payload_bytes,
            headers={
                "content-type": "application/json",
                "x-feexpay-webhook-secret": signature,
            },
        )
        assert duplicate_response.status_code == 200

        billing_status = client.get("/api/v1/billing/me")
        assert billing_status.status_code == 200
        billing_payload = billing_status.json()
        assert billing_payload["current_plan"] == "investisseur"
        assert billing_payload["current_subscription"]["status"] == "active"

        session_response = client.get("/api/v1/auth/session")
        assert session_response.status_code == 200
        assert session_response.json()["user"]["plan_code"] == "investisseur"

    async with sqlite_async_session_factory() as session:
        subscriptions = (
            await session.scalars(
                select(PlanSubscription).where(
                    PlanSubscription.user_profile_id.is_not(None),
                    PlanSubscription.plan_code == "investisseur",
                )
            )
        ).all()
        webhook_events = (
            await session.scalars(
                select(BillingWebhookEvent).where(BillingWebhookEvent.provider == "feexpay")
            )
        ).all()

    assert len(subscriptions) == 1
    assert len(webhook_events) == 1


async def test_billing_subscription_cancel_at_period_end_keeps_access_until_expiry(sqlite_async_session_factory, tmp_path: Path) -> None:
    await _create_schema(sqlite_async_session_factory)

    client, settings = _build_client(sqlite_async_session_factory, tmp_path)
    with client:
        _login(client)
        await _approve_investisseur_subscription(client, settings)

        response = client.post(
            "/api/v1/billing/subscription/cancel",
            json={"cancel_at_period_end": True},
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["current_plan"] == "investisseur"
        assert payload["current_subscription"]["plan_code"] == "investisseur"
        assert payload["current_subscription"]["lifecycle_state"] == "pending_cancellation"
        assert payload["current_subscription"]["cancel_at_period_end"] is True
        assert payload["current_subscription"]["cancel_requested_at"] is not None
        assert payload["current_subscription"]["canceled_at"] is None

        session_response = client.get("/api/v1/auth/session")
        assert session_response.status_code == 200
        assert session_response.json()["user"]["plan_code"] == "investisseur"

        compare_response = client.get("/api/v1/app/companies/compare?tickers=")
        assert compare_response.status_code == 200

    async with sqlite_async_session_factory() as session:
        subscription = await session.scalar(
            select(PlanSubscription).where(
                PlanSubscription.user_profile_id.is_not(None),
                PlanSubscription.plan_code == "investisseur",
            )
        )

    assert subscription is not None
    assert subscription.status == "active"
    assert subscription.metadata_json is not None
    assert subscription.metadata_json["cancel_at_period_end"] is True
    assert subscription.metadata_json["cancel_requested_at"] is not None


async def test_billing_subscription_cancel_immediately_downgrades_access(sqlite_async_session_factory, tmp_path: Path) -> None:
    await _create_schema(sqlite_async_session_factory)

    client, settings = _build_client(sqlite_async_session_factory, tmp_path)
    with client:
        _login(client)
        await _approve_investisseur_subscription(client, settings)

        response = client.post(
            "/api/v1/billing/subscription/cancel",
            json={"cancel_at_period_end": False},
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["current_plan"] == "standard"
        assert payload["current_subscription"]["plan_code"] == "standard"
        assert payload["current_subscription"]["cancel_at_period_end"] is False

        session_response = client.get("/api/v1/auth/session")
        assert session_response.status_code == 200
        assert session_response.json()["user"]["plan_code"] == "standard"

        compare_response = client.get("/api/v1/app/companies/compare?tickers=")
        assert compare_response.status_code == 403
        assert compare_response.json()["detail"]["error"] == "plan_upgrade_required"

    async with sqlite_async_session_factory() as session:
        subscription = await session.scalar(
            select(PlanSubscription).where(
                PlanSubscription.user_profile_id.is_not(None),
                PlanSubscription.plan_code == "investisseur",
            )
        )

    assert subscription is not None
    assert subscription.status == "canceled"
    assert subscription.ends_at is not None
    assert subscription.metadata_json is not None
    assert subscription.metadata_json["cancel_at_period_end"] is False
    assert subscription.metadata_json["cancellation_mode"] == "immediate"


async def test_billing_subscription_reactivate_clears_pending_cancellation(sqlite_async_session_factory, tmp_path: Path) -> None:
    await _create_schema(sqlite_async_session_factory)

    client, settings = _build_client(sqlite_async_session_factory, tmp_path)
    with client:
        _login(client)
        await _approve_investisseur_subscription(client, settings)

        cancel_response = client.post(
            "/api/v1/billing/subscription/cancel",
            json={"cancel_at_period_end": True},
        )
        assert cancel_response.status_code == 200

        reactivate_response = client.post("/api/v1/billing/subscription/reactivate")
        assert reactivate_response.status_code == 200
        payload = reactivate_response.json()
        assert payload["current_plan"] == "investisseur"
        assert payload["current_subscription"]["cancel_at_period_end"] is False
        assert payload["current_subscription"]["cancel_requested_at"] is None
        assert payload["current_subscription"]["canceled_at"] is None

        compare_response = client.get("/api/v1/app/companies/compare?tickers=")
        assert compare_response.status_code == 200

    async with sqlite_async_session_factory() as session:
        subscription = await session.scalar(
            select(PlanSubscription).where(
                PlanSubscription.user_profile_id.is_not(None),
                PlanSubscription.plan_code == "investisseur",
            )
        )

    assert subscription is not None
    assert subscription.metadata_json is not None
    assert "cancel_at_period_end" not in subscription.metadata_json
    assert "cancel_requested_at" not in subscription.metadata_json
    assert "canceled_at" not in subscription.metadata_json


async def test_billing_status_falls_back_to_standard_after_paid_subscription_expires(sqlite_async_session_factory, tmp_path: Path) -> None:
    await _create_schema(sqlite_async_session_factory)

    client, settings = _build_client(sqlite_async_session_factory, tmp_path)
    with client:
        _login(client)
        await _approve_investisseur_subscription(client, settings)

    async with sqlite_async_session_factory() as session:
        subscription = await session.scalar(
            select(PlanSubscription).where(
                PlanSubscription.user_profile_id.is_not(None),
                PlanSubscription.plan_code == "investisseur",
            )
        )
        assert subscription is not None
        subscription.ends_at = datetime.now(timezone.utc) - timedelta(days=10)
        await session.commit()

    with client:
        billing_status = client.get("/api/v1/billing/me")
        assert billing_status.status_code == 200
        payload = billing_status.json()
        assert payload["current_plan"] == "standard"
        assert payload["current_subscription"]["plan_code"] == "standard"

        session_response = client.get("/api/v1/auth/session")
        assert session_response.status_code == 200
        assert session_response.json()["user"]["plan_code"] == "standard"

        compare_response = client.get("/api/v1/app/companies/compare?tickers=")
        assert compare_response.status_code == 403
        assert compare_response.json()["detail"]["error"] == "plan_upgrade_required"


async def test_billing_status_keeps_paid_access_during_grace_period(sqlite_async_session_factory, tmp_path: Path) -> None:
    await _create_schema(sqlite_async_session_factory)

    client, settings = _build_client(sqlite_async_session_factory, tmp_path)
    with client:
        _login(client)
        await _approve_investisseur_subscription(client, settings)

    async with sqlite_async_session_factory() as session:
        subscription = await session.scalar(
            select(PlanSubscription).where(
                PlanSubscription.user_profile_id.is_not(None),
                PlanSubscription.plan_code == "investisseur",
            )
        )
        assert subscription is not None
        subscription.ends_at = datetime.now(timezone.utc) - timedelta(days=1)
        await session.commit()

    with client:
        billing_status = client.get("/api/v1/billing/me")
        assert billing_status.status_code == 200
        payload = billing_status.json()
        assert payload["current_plan"] == "investisseur"
        assert payload["current_subscription"]["status"] == "grace_period"
        assert payload["current_subscription"]["is_in_grace_period"] is True
        assert payload["current_subscription"]["grace_until"] is not None

        session_response = client.get("/api/v1/auth/session")
        assert session_response.status_code == 200
        assert session_response.json()["user"]["plan_code"] == "investisseur"

        compare_response = client.get("/api/v1/app/companies/compare?tickers=")
        assert compare_response.status_code == 200


async def test_feexpay_webhook_failed_payment_keeps_standard_access(sqlite_async_session_factory, tmp_path: Path) -> None:
    await _create_schema(sqlite_async_session_factory)

    client, settings = _build_client(sqlite_async_session_factory, tmp_path)
    with client:
        _login(client)

        checkout_response = client.post(
            "/api/v1/billing/checkout",
            json={"plan_code": "investisseur"},
        )
        assert checkout_response.status_code == 201
        checkout_id = checkout_response.json()["checkout_session"]["id"]

        payload = {
            "id": "evt_test_failed_001",
            "name": "transaction.failed",
            "entity": {
                "id": "txn_test_001",
                "reference": "ref_test_001",
                "status": "failed",
                "custom_metadata": {
                    "checkout_session_id": checkout_id,
                    "target_plan_code": "investisseur",
                },
            },
        }
        payload_bytes = json.dumps(payload).encode("utf-8")
        signature = _feexpay_signature(settings, payload_bytes)

        webhook_response = client.post(
            "/api/v1/billing/webhooks/feexpay",
            content=payload_bytes,
            headers={
                "content-type": "application/json",
                "x-feexpay-webhook-secret": signature,
            },
        )
        assert webhook_response.status_code == 200

        billing_status = client.get("/api/v1/billing/me")
        assert billing_status.status_code == 200
        payload = billing_status.json()
        assert payload["current_plan"] == "standard"
        assert payload["checkout_session"]["status"] == "failed"

        session_response = client.get("/api/v1/auth/session")
        assert session_response.status_code == 200
        assert session_response.json()["user"]["plan_code"] == "standard"

        compare_response = client.get("/api/v1/app/companies/compare?tickers=")
        assert compare_response.status_code == 403
        assert compare_response.json()["detail"]["error"] == "plan_upgrade_required"
