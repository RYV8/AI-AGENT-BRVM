from __future__ import annotations

import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Protocol

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import APIMessage
from app.api.whatsapp_schemas import (
    WhatsAppAccountResponse,
    WhatsAppHistoryItemResponse,
    WhatsAppOverviewResponse,
    WhatsAppSendPackResponse,
    WhatsAppVerificationConfirmResponse,
    WhatsAppVerificationStartResponse,
)
from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.db.models import (
    AnalysisReport,
    AnalysisRun,
    ListedCompany,
    UserPreference,
    WhatsAppAccount,
    WhatsAppMessage,
    WhatsAppVerificationChallenge,
)

logger = get_logger(__name__)


class WhatsAppServiceError(Exception):
    def __init__(self, status_code: int, error: str, detail: str | None = None):
        super().__init__(detail or error)
        self.status_code = status_code
        self.error = error
        self.detail = detail or error


@dataclass(slots=True)
class ProviderSendResult:
    provider_name: str
    provider_status: str
    provider_message_id: str | None = None
    metadata_json: dict[str, Any] | None = None


class WhatsAppProvider(Protocol):
    name: str

    async def send_verification_code(
        self,
        *,
        phone_e164: str,
        code: str,
        challenge_id: str,
    ) -> ProviderSendResult: ...

    async def send_text_message(
        self,
        *,
        phone_e164: str,
        body_text: str,
        metadata: dict[str, Any] | None = None,
    ) -> ProviderSendResult: ...


class ConsoleWhatsAppProvider:
    name = "console"

    async def send_verification_code(
        self,
        *,
        phone_e164: str,
        code: str,
        challenge_id: str,
    ) -> ProviderSendResult:
        logger.info(
            "whatsapp_console_verification",
            challenge_id=challenge_id,
            phone=mask_phone_e164(phone_e164),
            code=code,
        )
        return ProviderSendResult(
            provider_name=self.name,
            provider_status="sent",
            provider_message_id=f"console-verification-{challenge_id}",
            metadata_json={"channel": "console"},
        )

    async def send_text_message(
        self,
        *,
        phone_e164: str,
        body_text: str,
        metadata: dict[str, Any] | None = None,
    ) -> ProviderSendResult:
        message_id = f"console-message-{uuid.uuid4()}"
        logger.info(
            "whatsapp_console_message",
            phone=mask_phone_e164(phone_e164),
            message_id=message_id,
            metadata=metadata or {},
            preview=body_text[:320],
        )
        return ProviderSendResult(
            provider_name=self.name,
            provider_status="sent",
            provider_message_id=message_id,
            metadata_json={"channel": "console", **(metadata or {})},
        )


class TwilioWhatsAppProvider:
    name = "twilio"

    def __init__(self, settings: Settings):
        self.settings = settings

    async def send_verification_code(
        self,
        *,
        phone_e164: str,
        code: str,
        challenge_id: str,
    ) -> ProviderSendResult:
        ttl = self.settings.whatsapp_verification_code_ttl_minutes
        body = (
            "BRVM Insight\n"
            f"Code de verification: {code}\n"
            f"Ce code expire dans {ttl} minutes.\n"
            f"Reference: {challenge_id}"
        )
        return await self.send_text_message(
            phone_e164=phone_e164,
            body_text=body,
            metadata={"message_kind": "verification_code", "challenge_id": challenge_id},
        )

    async def send_text_message(
        self,
        *,
        phone_e164: str,
        body_text: str,
        metadata: dict[str, Any] | None = None,
    ) -> ProviderSendResult:
        account_sid = self.settings.whatsapp_twilio_account_sid
        auth_token = self.settings.whatsapp_twilio_auth_token_value
        from_number = self.settings.whatsapp_twilio_from_number
        if not account_sid or not auth_token or not from_number:
            raise WhatsAppServiceError(
                503,
                "whatsapp_provider_not_configured",
                "Twilio WhatsApp n'est pas configure sur cet environnement.",
            )

        payload: dict[str, str] = {
            "To": _twilio_whatsapp_number(phone_e164),
            "From": _twilio_whatsapp_number(from_number),
            "Body": body_text,
        }
        if self.settings.whatsapp_twilio_status_callback_url:
            payload["StatusCallback"] = self.settings.whatsapp_twilio_status_callback_url

        url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.post(url, data=payload, auth=(account_sid, auth_token))
        except httpx.HTTPError as exc:  # pragma: no cover - network runtime
            raise WhatsAppServiceError(
                503,
                "whatsapp_provider_unreachable",
                "Le provider WhatsApp est actuellement inaccessible.",
            ) from exc

        data: dict[str, Any]
        try:
            data = response.json()
        except ValueError:
            data = {"message": response.text}

        if response.status_code >= 400:
            detail = str(data.get("message") or data.get("error_message") or response.text or "whatsapp_delivery_failed")
            raise WhatsAppServiceError(503, "whatsapp_delivery_failed", detail)

        return ProviderSendResult(
            provider_name=self.name,
            provider_status=str(data.get("status") or "queued"),
            provider_message_id=str(data.get("sid") or ""),
            metadata_json={"channel": "twilio", **(metadata or {})},
        )


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _to_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _twilio_whatsapp_number(value: str) -> str:
    normalized = value.strip()
    if normalized.lower().startswith("whatsapp:"):
        return normalized
    return f"whatsapp:{normalized}"


def _clean_text(value: str | None, *, limit: int = 320) -> str:
    if not value:
        return ""
    compact = " ".join(
        value.replace("#", " ")
        .replace("*", " ")
        .replace("_", " ")
        .replace("`", " ")
        .replace(">", " ")
        .replace("-", " ")
        .split()
    )
    return compact[:limit].strip()


def normalize_phone_e164(value: str) -> str:
    raw = "".join(char for char in value.strip() if char.isdigit() or char == "+")
    if not raw:
        raise WhatsAppServiceError(
            400,
            "whatsapp_phone_invalid",
            "Saisissez un numero WhatsApp valide au format international.",
        )

    if raw.startswith("00"):
        raw = f"+{raw[2:]}"
    elif raw.startswith("+"):
        pass
    elif raw.startswith("0"):
        raise WhatsAppServiceError(
            400,
            "whatsapp_phone_invalid",
            "Utilisez le format international complet, par exemple +221770000000.",
        )
    else:
        raw = f"+{raw}"

    if raw.count("+") != 1 or not raw.startswith("+"):
        raise WhatsAppServiceError(
            400,
            "whatsapp_phone_invalid",
            "Le numero WhatsApp doit commencer par + et contenir uniquement des chiffres.",
        )

    digits = raw[1:]
    if not digits.isdigit() or len(digits) < 8 or len(digits) > 15:
        raise WhatsAppServiceError(
            400,
            "whatsapp_phone_invalid",
            "Le numero WhatsApp doit contenir entre 8 et 15 chiffres.",
        )

    return f"+{digits}"


def mask_phone_e164(value: str | None) -> str | None:
    if not value:
        return None
    normalized = value.strip()
    if len(normalized) <= 6:
        return f"{normalized[:2]}****"
    return f"{normalized[:4]} ** ** {normalized[-2:]}"


def is_plan_allowed_for_whatsapp(plan_code: str | None, settings: Settings | None = None) -> bool:
    if not plan_code:
        return False
    active_settings = settings or get_settings()
    allowed = set(active_settings.whatsapp_allowed_plan_codes)
    return plan_code.strip().lower() in allowed


async def apply_effective_whatsapp_preferences(
    db: AsyncSession,
    *,
    profile_id: str,
    plan_code: str | None,
    settings: Settings | None = None,
    preferences: UserPreference | None = None,
) -> UserPreference:
    active_settings = settings or get_settings()
    current_preferences = preferences
    if current_preferences is None:
        current_preferences = await db.scalar(
            select(UserPreference).where(UserPreference.user_profile_id == profile_id)
        )
    if current_preferences is None:
        current_preferences = UserPreference(user_profile_id=profile_id)
        db.add(current_preferences)
        await db.flush()

    account = await db.scalar(
        select(WhatsAppAccount).where(WhatsAppAccount.user_profile_id == profile_id)
    )
    is_verified = bool(
        account is not None
        and account.phone_e164
        and account.verification_status == "verified"
        and account.opt_out_at is None
    )
    current_preferences.whatsapp_number = account.phone_e164 if account and account.phone_e164 else None
    current_preferences.whatsapp_confirmed = is_verified
    if not is_verified or not is_plan_allowed_for_whatsapp(plan_code, active_settings):
        current_preferences.auto_send = False
    return current_preferences


class WhatsAppService:
    def __init__(self, settings: Settings | None = None, provider: WhatsAppProvider | None = None):
        self.settings = settings or get_settings()
        self.provider = provider or self._build_provider()

    def _build_provider(self) -> WhatsAppProvider:
        provider_name = self.settings.whatsapp_provider.strip().lower()
        if provider_name == "console":
            return ConsoleWhatsAppProvider()
        if provider_name == "twilio":
            return TwilioWhatsAppProvider(self.settings)
        raise WhatsAppServiceError(
            503,
            "whatsapp_provider_unknown",
            f"Provider WhatsApp inconnu: {self.settings.whatsapp_provider}",
        )

    async def _get_account(self, db: AsyncSession, *, profile_id: str) -> WhatsAppAccount | None:
        return await db.scalar(select(WhatsAppAccount).where(WhatsAppAccount.user_profile_id == profile_id))

    async def _get_or_create_account(self, db: AsyncSession, *, profile_id: str) -> WhatsAppAccount:
        account = await self._get_account(db, profile_id=profile_id)
        if account is not None:
            return account
        account = WhatsAppAccount(user_profile_id=profile_id, provider_name=self.provider.name)
        db.add(account)
        await db.flush()
        return account

    async def _expire_pending_challenges(self, db: AsyncSession, *, profile_id: str) -> None:
        now = _utc_now()
        rows = (
            await db.scalars(
                select(WhatsAppVerificationChallenge).where(
                    WhatsAppVerificationChallenge.user_profile_id == profile_id,
                    WhatsAppVerificationChallenge.status == "pending",
                )
            )
        ).all()
        for row in rows:
            if _to_utc(row.expires_at) <= now:
                row.status = "expired"
            elif row.attempts_count >= row.max_attempts:
                row.status = "attempts_exhausted"
        await db.flush()

    async def _latest_pending_challenge(
        self,
        db: AsyncSession,
        *,
        profile_id: str,
    ) -> WhatsAppVerificationChallenge | None:
        await self._expire_pending_challenges(db, profile_id=profile_id)
        return await db.scalar(
            select(WhatsAppVerificationChallenge)
            .where(
                WhatsAppVerificationChallenge.user_profile_id == profile_id,
                WhatsAppVerificationChallenge.status == "pending",
            )
            .order_by(WhatsAppVerificationChallenge.created_at.desc())
            .limit(1)
        )

    async def _ensure_phone_is_available(self, db: AsyncSession, *, profile_id: str, phone_e164: str) -> None:
        conflict = await db.scalar(
            select(WhatsAppAccount).where(
                WhatsAppAccount.phone_e164 == phone_e164,
                WhatsAppAccount.user_profile_id != profile_id,
            )
        )
        if conflict is not None:
            raise WhatsAppServiceError(
                409,
                "whatsapp_phone_already_linked",
                "Ce numero WhatsApp est deja associe a un autre compte.",
            )

    async def _invalidate_pending_challenges(self, db: AsyncSession, *, profile_id: str) -> None:
        rows = (
            await db.scalars(
                select(WhatsAppVerificationChallenge).where(
                    WhatsAppVerificationChallenge.user_profile_id == profile_id,
                    WhatsAppVerificationChallenge.status == "pending",
                )
            )
        ).all()
        for row in rows:
            row.status = "superseded"
        await db.flush()

    async def _serialize_account(
        self,
        db: AsyncSession,
        *,
        profile_id: str,
        plan_code: str,
    ) -> WhatsAppAccountResponse:
        account = await self._get_account(db, profile_id=profile_id)
        pending = await self._latest_pending_challenge(db, profile_id=profile_id)
        phone_number = account.phone_e164 if account and account.phone_e164 else None
        verified = bool(
            account is not None
            and account.phone_e164
            and account.verification_status == "verified"
            and account.opt_out_at is None
        )
        plan_allowed = is_plan_allowed_for_whatsapp(plan_code, self.settings)
        masked_target = pending.phone_e164 if pending and pending.phone_e164 else phone_number
        if account is None and pending is None:
            verification_status = "unlinked"
        elif verified:
            verification_status = "verified"
        elif pending is not None:
            verification_status = "pending_verification"
        elif account is not None:
            verification_status = account.verification_status
        else:
            verification_status = "unlinked"

        return WhatsAppAccountResponse(
            id=account.id if account else None,
            phone_number=phone_number,
            masked_phone_number=mask_phone_e164(masked_target),
            draft_phone_number=pending.phone_e164 if pending else None,
            verification_status=verification_status,
            verified=verified,
            provider_name=(account.provider_name if account else None) or (pending.provider_name if pending else None),
            verified_at=account.verified_at if account else None,
            verification_requested_at=account.verification_requested_at if account else None,
            pending_challenge_id=pending.id if pending else None,
            pending_challenge_expires_at=_to_utc(pending.expires_at) if pending else None,
            plan_code=plan_code,
            plan_allowed=plan_allowed,
            can_send_messages=verified and plan_allowed,
            can_auto_send=verified and plan_allowed,
            opt_out_at=account.opt_out_at if account else None,
            last_inbound_at=account.last_inbound_at if account else None,
            last_outbound_at=account.last_outbound_at if account else None,
        )

    def _history_status(self, provider_status: str) -> str:
        normalized = (provider_status or "").strip().lower()
        if normalized in {"sent", "delivered", "read"}:
            return "sent"
        if normalized in {"queued", "accepted", "scheduled", "sending"}:
            return "queued"
        return "error"

    def _serialize_history_item(self, row: WhatsAppMessage) -> WhatsAppHistoryItemResponse:
        trigger = row.trigger_source if row.trigger_source in {"manual", "auto", "system"} else "manual"
        return WhatsAppHistoryItemResponse(
            id=row.id,
            ticker=row.company_symbol,
            company_name=row.company_name_snapshot,
            assets=list(row.asset_types_json or []),
            status=self._history_status(row.provider_status),
            provider_status=row.provider_status,
            phone=mask_phone_e164(row.recipient_phone_e164) or "numero masque",
            trigger=trigger,
            date=row.sent_at or row.failed_at or row.created_at,
            error_detail=row.error_detail,
        )

    async def _history(self, db: AsyncSession, *, profile_id: str, limit: int = 20) -> list[WhatsAppHistoryItemResponse]:
        rows = (
            await db.scalars(
                select(WhatsAppMessage)
                .where(
                    WhatsAppMessage.user_profile_id == profile_id,
                    WhatsAppMessage.message_kind == "analysis_pack",
                )
                .order_by(WhatsAppMessage.created_at.desc())
                .limit(limit)
            )
        ).all()
        return [self._serialize_history_item(row) for row in rows]

    async def get_overview(
        self,
        db: AsyncSession,
        *,
        profile_id: str,
        plan_code: str,
    ) -> WhatsAppOverviewResponse:
        account = await self._serialize_account(db, profile_id=profile_id, plan_code=plan_code)
        history = await self._history(db, profile_id=profile_id)
        return WhatsAppOverviewResponse(account=account, history=history)

    async def start_verification(
        self,
        db: AsyncSession,
        *,
        profile_id: str,
        plan_code: str,
        phone_number: str,
        consent: bool,
    ) -> WhatsAppVerificationStartResponse:
        if not consent:
            raise WhatsAppServiceError(
                400,
                "whatsapp_consent_required",
                "Le consentement WhatsApp est obligatoire avant l'envoi du code.",
            )
        if not is_plan_allowed_for_whatsapp(plan_code, self.settings):
            raise WhatsAppServiceError(
                403,
                "whatsapp_plan_upgrade_required",
                "WhatsApp est reserve aux plans Investisseur et Pro.",
            )

        normalized_phone = normalize_phone_e164(phone_number)
        await self._ensure_phone_is_available(db, profile_id=profile_id, phone_e164=normalized_phone)

        account = await self._get_or_create_account(db, profile_id=profile_id)
        await self._invalidate_pending_challenges(db, profile_id=profile_id)

        now = _utc_now()
        code = f"{secrets.randbelow(1_000_000):06d}"
        challenge_id = str(uuid.uuid4())
        account.phone_e164 = normalized_phone
        account.verification_status = "pending_verification"
        account.provider_name = self.provider.name
        account.verified_at = None
        account.verification_requested_at = now
        account.opt_in_captured_at = now
        account.opt_out_at = None

        challenge = WhatsAppVerificationChallenge(
            id=challenge_id,
            user_profile_id=profile_id,
            whatsapp_account_id=account.id,
            phone_e164=normalized_phone,
            code_hash=_hash_code(challenge_id, code),
            status="pending",
            attempts_count=0,
            max_attempts=self.settings.whatsapp_verification_max_attempts,
            expires_at=now + timedelta(minutes=self.settings.whatsapp_verification_code_ttl_minutes),
            last_sent_at=now,
            provider_name=self.provider.name,
            metadata_json={"masked_phone": mask_phone_e164(normalized_phone)},
        )
        db.add(challenge)
        await apply_effective_whatsapp_preferences(
            db,
            profile_id=profile_id,
            plan_code=plan_code,
            settings=self.settings,
        )
        await db.flush()

        debug_code: str | None = code if self.settings.whatsapp_console_expose_code else None
        try:
            provider_result = await self.provider.send_verification_code(
                phone_e164=normalized_phone,
                code=code,
                challenge_id=challenge_id,
            )
        except WhatsAppServiceError:
            challenge.status = "delivery_failed"
            await db.commit()
            raise
        except Exception as exc:  # pragma: no cover - defensive guard
            challenge.status = "delivery_failed"
            await db.commit()
            raise WhatsAppServiceError(
                503,
                "whatsapp_delivery_failed",
                "Le code de verification n'a pas pu etre envoye sur WhatsApp.",
            ) from exc

        challenge.provider_name = provider_result.provider_name
        challenge.provider_message_id = provider_result.provider_message_id
        challenge.metadata_json = {**(challenge.metadata_json or {}), **(provider_result.metadata_json or {})}
        await db.commit()

        return WhatsAppVerificationStartResponse(
            message="verification_code_sent",
            account=await self._serialize_account(db, profile_id=profile_id, plan_code=plan_code),
            challenge_id=challenge.id,
            expires_at=_to_utc(challenge.expires_at),
            debug_code=debug_code,
        )

    async def confirm_verification(
        self,
        db: AsyncSession,
        *,
        profile_id: str,
        plan_code: str,
        challenge_id: str,
        code: str,
    ) -> WhatsAppVerificationConfirmResponse:
        if not is_plan_allowed_for_whatsapp(plan_code, self.settings):
            raise WhatsAppServiceError(
                403,
                "whatsapp_plan_upgrade_required",
                "WhatsApp est reserve aux plans Investisseur et Pro.",
            )

        challenge = await db.scalar(
            select(WhatsAppVerificationChallenge).where(
                WhatsAppVerificationChallenge.id == challenge_id,
                WhatsAppVerificationChallenge.user_profile_id == profile_id,
            )
        )
        if challenge is None:
            raise WhatsAppServiceError(404, "whatsapp_challenge_not_found", "Ce challenge de verification est introuvable.")

        now = _utc_now()
        if challenge.status != "pending":
            raise WhatsAppServiceError(
                409,
                "whatsapp_challenge_inactive",
                "Ce code n'est plus actif. Demandez un nouveau code.",
            )
        if _to_utc(challenge.expires_at) <= now:
            challenge.status = "expired"
            await db.commit()
            raise WhatsAppServiceError(
                400,
                "whatsapp_verification_code_expired",
                "Le code a expire. Demandez un nouveau code.",
            )
        if challenge.attempts_count >= challenge.max_attempts:
            challenge.status = "attempts_exhausted"
            await db.commit()
            raise WhatsAppServiceError(
                429,
                "whatsapp_verification_attempts_exhausted",
                "Le nombre maximal de tentatives a ete atteint.",
            )
        if challenge.code_hash != _hash_code(challenge.id, code.strip()):
            challenge.attempts_count += 1
            if challenge.attempts_count >= challenge.max_attempts:
                challenge.status = "attempts_exhausted"
            await db.commit()
            remaining = max(0, challenge.max_attempts - challenge.attempts_count)
            raise WhatsAppServiceError(
                400,
                "whatsapp_verification_code_invalid",
                f"Code invalide. Tentatives restantes: {remaining}.",
            )

        account = await self._get_or_create_account(db, profile_id=profile_id)
        await self._ensure_phone_is_available(db, profile_id=profile_id, phone_e164=challenge.phone_e164)
        account.phone_e164 = challenge.phone_e164
        account.verification_status = "verified"
        account.provider_name = challenge.provider_name or self.provider.name
        account.verified_at = now
        account.verification_requested_at = account.verification_requested_at or challenge.created_at
        account.opt_out_at = None

        challenge.status = "verified"
        challenge.verified_at = now

        others = (
            await db.scalars(
                select(WhatsAppVerificationChallenge).where(
                    WhatsAppVerificationChallenge.user_profile_id == profile_id,
                    WhatsAppVerificationChallenge.status == "pending",
                    WhatsAppVerificationChallenge.id != challenge.id,
                )
            )
        ).all()
        for row in others:
            row.status = "superseded"

        await apply_effective_whatsapp_preferences(
            db,
            profile_id=profile_id,
            plan_code=plan_code,
            settings=self.settings,
        )
        await db.commit()

        return WhatsAppVerificationConfirmResponse(
            message="whatsapp_verified",
            account=await self._serialize_account(db, profile_id=profile_id, plan_code=plan_code),
        )

    async def unlink_account(
        self,
        db: AsyncSession,
        *,
        profile_id: str,
        plan_code: str,
    ) -> APIMessage:
        account = await self._get_account(db, profile_id=profile_id)
        if account is not None:
            last_phone = account.phone_e164
            account.phone_e164 = None
            account.verification_status = "unlinked"
            account.verified_at = None
            account.verification_requested_at = None
            account.opt_out_at = _utc_now()
            account.metadata_json = {**(account.metadata_json or {}), "last_unlinked_phone": last_phone}

        rows = (
            await db.scalars(
                select(WhatsAppVerificationChallenge).where(
                    WhatsAppVerificationChallenge.user_profile_id == profile_id,
                    WhatsAppVerificationChallenge.status == "pending",
                )
            )
        ).all()
        for row in rows:
            row.status = "cancelled"

        await apply_effective_whatsapp_preferences(
            db,
            profile_id=profile_id,
            plan_code=plan_code,
            settings=self.settings,
        )
        await db.commit()
        return APIMessage(message="whatsapp_unlinked", detail="Le numero WhatsApp a ete dissocie du compte.")

    async def send_analysis_pack(
        self,
        db: AsyncSession,
        *,
        profile_id: str,
        plan_code: str,
        analysis_id: str,
        asset_types: list[str],
        trigger_source: str,
    ) -> WhatsAppSendPackResponse:
        if not is_plan_allowed_for_whatsapp(plan_code, self.settings):
            raise WhatsAppServiceError(
                403,
                "whatsapp_plan_upgrade_required",
                "WhatsApp est reserve aux plans Investisseur et Pro.",
            )

        account = await self._get_account(db, profile_id=profile_id)
        if account is None or not account.phone_e164 or account.verification_status != "verified" or account.opt_out_at is not None:
            raise WhatsAppServiceError(
                400,
                "whatsapp_not_verified",
                "Associez d'abord un numero WhatsApp verifie avant d'envoyer un pack.",
            )

        run = await db.scalar(select(AnalysisRun).where(AnalysisRun.id == analysis_id))
        if run is None or run.status != "completed" or run.requested_by_profile_id not in {None, profile_id}:
            raise WhatsAppServiceError(
                404,
                "analysis_not_found",
                "Aucune analyse persistante exploitable n'a ete trouvee pour cet envoi.",
            )

        report = await db.scalar(select(AnalysisReport).where(AnalysisReport.analysis_run_id == run.id))
        if report is None:
            raise WhatsAppServiceError(
                409,
                "analysis_report_not_found",
                "L'analyse existe mais son rapport n'est pas encore disponible.",
            )

        company_name = await db.scalar(
            select(ListedCompany.company_name).where(ListedCompany.symbol == run.company_symbol)
        )
        company_name = company_name or run.company_symbol
        normalized_assets = _normalize_asset_types(asset_types)
        now = _utc_now()
        body_text = _build_analysis_pack_message(
            settings=self.settings,
            run=run,
            report=report,
            company_name=company_name,
            asset_types=normalized_assets,
        )

        message = WhatsAppMessage(
            user_profile_id=profile_id,
            whatsapp_account_id=account.id,
            analysis_run_id=run.id,
            company_symbol=run.company_symbol,
            company_name_snapshot=company_name,
            direction="outbound",
            message_kind="analysis_pack",
            trigger_source=trigger_source if trigger_source in {"manual", "auto", "system"} else "manual",
            recipient_phone_e164=account.phone_e164,
            asset_types_json=normalized_assets,
            body_text=body_text,
            provider_name=self.provider.name,
            provider_status="queued",
            metadata_json={"analysis_id": run.id},
        )
        db.add(message)
        await db.flush()

        try:
            provider_result = await self.provider.send_text_message(
                phone_e164=account.phone_e164,
                body_text=body_text,
                metadata={"analysis_id": run.id, "message_id": message.id, "asset_types": normalized_assets},
            )
        except WhatsAppServiceError as exc:
            message.provider_status = "error"
            message.error_detail = exc.detail
            message.failed_at = now
            await db.commit()
            raise
        except Exception as exc:  # pragma: no cover - defensive guard
            message.provider_status = "error"
            message.error_detail = str(exc)
            message.failed_at = now
            await db.commit()
            raise WhatsAppServiceError(
                503,
                "whatsapp_delivery_failed",
                "Le pack n'a pas pu etre envoye sur WhatsApp.",
            ) from exc

        message.provider_name = provider_result.provider_name
        message.provider_message_id = provider_result.provider_message_id
        message.provider_status = provider_result.provider_status or "sent"
        message.metadata_json = {**(message.metadata_json or {}), **(provider_result.metadata_json or {})}
        message.sent_at = now
        account.last_outbound_at = now
        await db.commit()

        return WhatsAppSendPackResponse(
            message="whatsapp_pack_sent",
            delivery=self._serialize_history_item(message),
        )


def _hash_code(challenge_id: str, code: str) -> str:
    return hashlib.sha256(f"{challenge_id}:{code}".encode("utf-8")).hexdigest()


def _normalize_asset_types(asset_types: list[str] | None) -> list[str]:
    normalized: list[str] = []
    for item in asset_types or []:
        candidate = item.strip().lower()
        if candidate in {"text", "audio", "video"} and candidate not in normalized:
            normalized.append(candidate)
    return normalized or ["text"]


def _extract_positive_points(report_json: dict[str, Any] | None, *, limit: int = 2) -> list[str]:
    if not isinstance(report_json, dict):
        return []
    raw = report_json.get("positive_factors")
    if not isinstance(raw, list):
        return []

    items: list[str] = []
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        title = str(entry.get("title") or "").strip()
        detail = str(entry.get("detail") or "").strip()
        candidate = detail or title
        if not candidate:
            continue
        if title and detail and not detail.lower().startswith(title.lower()):
            candidate = f"{title}: {detail}"
        items.append(_clean_text(candidate, limit=120))
        if len(items) >= limit:
            break
    return items


def _extract_primary_risk(report_json: dict[str, Any] | None) -> str | None:
    if not isinstance(report_json, dict):
        return None
    raw = report_json.get("risks")
    if not isinstance(raw, list) or not raw:
        return None
    first = raw[0]
    if isinstance(first, dict):
        title = str(first.get("title") or "").strip()
        detail = str(first.get("detail") or "").strip()
        candidate = detail or title
        if title and detail and not detail.lower().startswith(title.lower()):
            candidate = f"{title}: {detail}"
        return _clean_text(candidate, limit=140)
    if isinstance(first, str):
        return _clean_text(first, limit=140)
    return None


def _summary_from_report(report: AnalysisReport) -> str:
    points = _extract_positive_points(report.report_json, limit=1)
    if points:
        return points[0]
    summary = _clean_text(report.markdown_report, limit=240)
    if summary:
        return summary
    return "Synthese indisponible pour le moment."


def _format_assets_for_message(asset_types: list[str]) -> str:
    labels = {
        "text": "texte",
        "audio": "audio",
        "video": "video",
    }
    return ", ".join(labels[item] for item in asset_types if item in labels)


def _public_content_link(settings: Settings, symbol: str) -> str:
    base_url = settings.app_public_base_url or f"http://localhost:{settings.frontend_port}"
    return f"{base_url}/app/contenu/{symbol.upper()}"


def _build_analysis_pack_message(
    *,
    settings: Settings,
    run: AnalysisRun,
    report: AnalysisReport,
    company_name: str,
    asset_types: list[str],
) -> str:
    confidence_pct = round(float(report.confidence or 0) * 100)
    score = round(float(report.score or 0), 1)
    summary = _summary_from_report(report)
    positives = _extract_positive_points(report.report_json)
    primary_risk = _extract_primary_risk(report.report_json)
    lines = [
        f"BRVM Insight | {company_name} ({run.company_symbol})",
        f"Verdict: {report.recommendation}",
        f"Score: {score}/100 | Confiance: {confidence_pct}%",
        "",
        f"Synthese: {summary}",
    ]
    if positives:
        lines.append("")
        lines.append("Points cles:")
        for item in positives:
            lines.append(f"- {item}")
    if primary_risk:
        lines.append("")
        lines.append(f"Risque principal: {primary_risk}")
    lines.extend(
        [
            "",
            f"Formats demandes: {_format_assets_for_message(asset_types)}.",
            f"Fiche complete: {_public_content_link(settings, run.company_symbol)}",
        ]
    )
    return "\n".join(lines)


def get_whatsapp_service() -> WhatsAppService:
    return WhatsAppService()
