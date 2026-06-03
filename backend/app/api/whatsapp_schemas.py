from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class WhatsAppAccountResponse(BaseModel):
    id: str | None = None
    phone_number: str | None = None
    masked_phone_number: str | None = None
    draft_phone_number: str | None = None
    verification_status: str
    verified: bool
    provider_name: str | None = None
    verified_at: datetime | None = None
    verification_requested_at: datetime | None = None
    pending_challenge_id: str | None = None
    pending_challenge_expires_at: datetime | None = None
    plan_code: str
    plan_allowed: bool
    can_send_messages: bool
    can_auto_send: bool
    opt_out_at: datetime | None = None
    last_inbound_at: datetime | None = None
    last_outbound_at: datetime | None = None


class WhatsAppHistoryItemResponse(BaseModel):
    id: str
    ticker: str | None = None
    company_name: str | None = None
    assets: list[str] = Field(default_factory=list)
    status: Literal["queued", "sent", "error"]
    provider_status: str
    phone: str
    trigger: Literal["manual", "auto", "system"]
    date: datetime
    error_detail: str | None = None


class WhatsAppOverviewResponse(BaseModel):
    account: WhatsAppAccountResponse
    history: list[WhatsAppHistoryItemResponse] = Field(default_factory=list)


class WhatsAppVerificationStartRequest(BaseModel):
    phone_number: str = Field(min_length=8, max_length=32)
    consent: bool = Field(default=False)

    @field_validator("phone_number")
    @classmethod
    def normalize_phone_number(cls, value: str) -> str:
        return value.strip()


class WhatsAppVerificationStartResponse(BaseModel):
    message: str
    account: WhatsAppAccountResponse
    challenge_id: str
    expires_at: datetime
    debug_code: str | None = None


class WhatsAppVerificationConfirmRequest(BaseModel):
    challenge_id: str = Field(min_length=8, max_length=64)
    code: str = Field(min_length=4, max_length=8)

    @field_validator("challenge_id", "code")
    @classmethod
    def trim_values(cls, value: str) -> str:
        return value.strip()


class WhatsAppVerificationConfirmResponse(BaseModel):
    message: str
    account: WhatsAppAccountResponse


class WhatsAppSendPackRequest(BaseModel):
    analysis_id: str = Field(min_length=8, max_length=64)
    asset_types: list[Literal["text", "audio", "video"]] = Field(default_factory=list)
    trigger: Literal["manual", "auto"] = "manual"


class WhatsAppSendPackResponse(BaseModel):
    message: str
    delivery: WhatsAppHistoryItemResponse

