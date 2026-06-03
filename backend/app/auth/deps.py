from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.access_policy import AccessRule, build_access_denied_detail, get_endpoint_access_rule, has_authenticated_access
from app.auth.service import AuthenticatedUser, AuthService, get_auth_service
from app.core.config import get_settings
from app.db.session import get_db_session


async def get_current_authenticated_user(
    request: Request,
    db: AsyncSession = Depends(get_db_session),
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthenticatedUser | None:
    return await auth_service.get_authenticated_user(db, request=request)


async def require_authenticated_user(
    auth: AuthenticatedUser | None = Depends(get_current_authenticated_user),
) -> AuthenticatedUser:
    if auth is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={"error": "authentication_required"})
    return auth


def require_role(*required_roles: str) -> Callable[..., AuthenticatedUser]:
    rule = AccessRule(
        key="role.requirement",
        label="Role requirement",
        auth_required=True,
        required_roles=tuple(required_roles),
    )

    async def dependency(auth: AuthenticatedUser = Depends(require_authenticated_user)) -> AuthenticatedUser:
        if not has_authenticated_access(auth, rule):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=build_access_denied_detail(rule))
        return auth

    return dependency


def require_endpoint_access(resource_key: str) -> Callable[..., AuthenticatedUser | None]:
    rule = get_endpoint_access_rule(resource_key)

    if rule.service_secret_required:
        async def dependency(
            x_service_secret: str | None = Header(default=None),
            authorization: str | None = Header(default=None),
        ) -> None:
            await require_service_secret(x_service_secret=x_service_secret, authorization=authorization)

        return dependency

    if not rule.auth_required:
        async def dependency() -> None:
            return None

        return dependency

    async def dependency(auth: AuthenticatedUser = Depends(require_authenticated_user)) -> AuthenticatedUser:
        if not has_authenticated_access(auth, rule):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=build_access_denied_detail(rule))
        return auth

    return dependency


async def require_service_secret(
    x_service_secret: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
) -> None:
    expected = get_settings().service_api_secret
    bearer = None
    if authorization and authorization.lower().startswith("bearer "):
        bearer = authorization[7:].strip()
    candidate = x_service_secret or bearer
    if not candidate or candidate != expected:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={"error": "service_secret_invalid"})
