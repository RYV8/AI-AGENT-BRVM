from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class BillingPlanResponse(BaseModel):
    code: str
    label: str
    description: str
    price_minor: int
    currency_iso: str
    checkout_enabled: bool
    contact_only: bool


class BillingSubscriptionResponse(BaseModel):
    plan_code: str
    status: str
    lifecycle_state: str
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    grace_until: datetime | None = None
    is_in_grace_period: bool
    provider: str | None = None
    cancel_requested_at: datetime | None = None
    canceled_at: datetime | None = None
    cancel_at_period_end: bool = False
    analysis_quota: int | None = None
    analysis_used: int | None = None
    analysis_remaining: int | None = None


class BillingCheckoutSessionResponse(BaseModel):
    id: str
    target_plan_code: str
    status: str
    amount_minor: int
    currency_iso: str
    payment_url: str | None = None
    expires_at: datetime | None = None
    created_at: datetime
    approved_at: datetime | None = None


class BillingStatusResponse(BaseModel):
    current_plan: str
    current_plan_label: str
    current_subscription: BillingSubscriptionResponse
    available_plans: list[BillingPlanResponse] = Field(default_factory=list)
    checkout_session: BillingCheckoutSessionResponse | None = None


class BillingCheckoutRequest(BaseModel):
    plan_code: str = Field(min_length=1, max_length=32)

    @field_validator("plan_code")
    @classmethod
    def normalize_plan_code(cls, value: str) -> str:
        return value.strip().lower()


class BillingCheckoutResponse(BaseModel):
    message: str
    payment_url: str
    target_plan: BillingPlanResponse
    checkout_session: BillingCheckoutSessionResponse


class BillingSubscriptionCancelRequest(BaseModel):
    cancel_at_period_end: bool = True
