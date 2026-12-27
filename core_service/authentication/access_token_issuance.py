"""`AccessTokenIssuance`: issues and verifies the JWT an authenticated account sends with each request (FR-25, D8).

The token says who the account is, in which tenant, and for which password
version (`sub`, `tenant_id`, `password_version`). It carries no account type
and no permissions: those are read from the tenant database on every request,
so a deactivated account or a changed type takes effect at once, and a password
reset (which raises the version) logs the account out everywhere.

`purpose` keeps the kinds of token apart: a password reset link
(`password_reset_token_issuance.py`) can never be used as an access token, and a
super admin's platform token (FR-01: `sub` and `password_version` only, no tenant)
is refused by every tenant route, as a tenant token is by every platform route.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt

from core_service.authentication.authentication_domain_errors import AuthenticationRequired

_ALGORITHM = "HS256"
_ACCESS_TOKEN_PURPOSE = "access"
_PLATFORM_ACCESS_TOKEN_PURPOSE = "platform_access"


@dataclass(frozen=True, slots=True)
class AccessTokenClaims:
    account_id: UUID
    tenant_id: UUID
    password_version: int


@dataclass(frozen=True, slots=True)
class PlatformAccessTokenClaims:
    super_admin_account_id: UUID
    password_version: int


class AccessTokenIssuance:
    def __init__(
        self,
        signing_key: str,
        lifetime: timedelta,
        current_time: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        if len(signing_key) < 32:
            raise ValueError("The access token signing key needs at least 32 characters.")
        self._signing_key = signing_key
        self._lifetime = lifetime
        self._current_time = current_time

    def issue_access_token(self, account_id: UUID, tenant_id: UUID, password_version: int) -> str:
        issued_at = self._current_time()
        claims = {
            "sub": str(account_id),
            "tenant_id": str(tenant_id),
            "password_version": password_version,
            "purpose": _ACCESS_TOKEN_PURPOSE,
            "iat": issued_at,
            "exp": issued_at + self._lifetime,
        }
        return jwt.encode(claims, self._signing_key, algorithm=_ALGORITHM)

    def verify_access_token(self, access_token: str) -> AccessTokenClaims:
        try:
            claims = jwt.decode(
                access_token,
                self._signing_key,
                algorithms=[_ALGORITHM],
                options={"require": ["sub", "exp", "tenant_id", "password_version", "purpose"]},
            )
            if claims["purpose"] != _ACCESS_TOKEN_PURPOSE:
                raise AuthenticationRequired()
            return AccessTokenClaims(
                account_id=UUID(claims["sub"]),
                tenant_id=UUID(claims["tenant_id"]),
                password_version=int(claims["password_version"]),
            )
        except (jwt.PyJWTError, KeyError, ValueError, TypeError) as error:
            raise AuthenticationRequired() from error

    def issue_platform_access_token(self, super_admin_account_id: UUID, password_version: int) -> str:
        issued_at = self._current_time()
        claims = {
            "sub": str(super_admin_account_id),
            "password_version": password_version,
            "purpose": _PLATFORM_ACCESS_TOKEN_PURPOSE,
            "iat": issued_at,
            "exp": issued_at + self._lifetime,
        }
        return jwt.encode(claims, self._signing_key, algorithm=_ALGORITHM)

    def verify_platform_access_token(self, access_token: str) -> PlatformAccessTokenClaims:
        try:
            claims = jwt.decode(
                access_token,
                self._signing_key,
                algorithms=[_ALGORITHM],
                options={"require": ["sub", "exp", "password_version", "purpose"]},
            )
            if claims["purpose"] != _PLATFORM_ACCESS_TOKEN_PURPOSE:
                raise AuthenticationRequired()
            return PlatformAccessTokenClaims(UUID(claims["sub"]), int(claims["password_version"]))
        except (jwt.PyJWTError, KeyError, ValueError, TypeError) as error:
            raise AuthenticationRequired() from error
