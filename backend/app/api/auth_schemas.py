from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class AuthLoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class AuthSignupRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=255)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("full_name")
    @classmethod
    def normalize_full_name(cls, value: str) -> str:
        return value.strip()


class AuthPasswordResetRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class AuthUserResponse(BaseModel):
    id: str
    email: str
    full_name: str | None = None
    avatar_url: str | None = None
    roles: list[str] = Field(default_factory=list)
    plan_code: str
    email_verified: bool


class UserPreferenceResponse(BaseModel):
    risk_profile: str
    whatsapp_number: str | None = None
    whatsapp_confirmed: bool
    auto_send: bool
    audio_duration: int
    video_duration: int
    level: str
    style: str


class UserPreferenceUpdateRequest(BaseModel):
    risk_profile: str | None = Field(default=None, max_length=32)
    auto_send: bool | None = None
    audio_duration: int | None = Field(default=None, ge=1, le=30)
    video_duration: int | None = Field(default=None, ge=30, le=900)
    level: str | None = Field(default=None, max_length=32)
    style: str | None = Field(default=None, max_length=32)

    @field_validator("risk_profile", "level", "style")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().lower()
        return normalized or None


class AuthSessionResponse(BaseModel):
    authenticated: bool
    user: AuthUserResponse | None = None
    preferences: UserPreferenceResponse | None = None
    message: str | None = None
