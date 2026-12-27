"""`PasswordResetTokenIssuance`: the token inside a password reset link (FR-27).

A signed JWT naming the account, its tenant and the password version it was
issued for, valid for `PASSWORD_RESET_LINK_LIFETIME`. Nothing is stored for it:
- it works once, because the reset raises the account's password version;
- it stops working if the password changes another way in the meantime.

It is signed with a key derived from the access token key and carries its own
`purpose`, so it can never be used as an access token, nor an access token as a
reset link.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt

from core_service.authentication.authentication_domain_errors import PasswordResetLinkInvalid

PASSWORD_RESET_LINK_LIFETIME = timedelta(minutes=30)
_ALGORITHM = "HS256"
_PASSWORD_RESET_PURPOSE = "password_reset"


@dataclass(frozen=True, slots=True)
class PasswordResetTokenClaims:
    account_id: UUID
    tenant_id: UUID
    password_version: int


class PasswordResetTokenIssuance:
    def __init__(
        self,
        access_token_signing_key: str,
        lifetime: timedelta = PASSWORD_RESET_LINK_LIFETIME,
        current_time: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._signing_key = f"{access_token_signing_key}:{_PASSWORD_RESET_PURPOSE}"
        self._lifetime = lifetime
        self._current_time = current_time

    @property
    def lifetime(self) -> timedelta:
        return self._lifetime

    def issue_password_reset_token(self, account_id: UUID, tenant_id: UUID, password_version: int) -> str:
        issued_at = self._current_time()
        claims = {
            "sub": str(account_id),
            "tenant_id": str(tenant_id),
            "password_version": password_version,
            "purpose": _PASSWORD_RESET_PURPOSE,
            "iat": issued_at,
            "exp": issued_at + self._lifetime,
        }
        return jwt.encode(claims, self._signing_key, algorithm=_ALGORITHM)

    def verify_password_reset_token(self, password_reset_token: str) -> PasswordResetTokenClaims:
        """Raises `PasswordResetLinkInvalid` for a forged, expired or foreign token."""
        try:
            claims = jwt.decode(
                password_reset_token,
                self._signing_key,
                algorithms=[_ALGORITHM],
                options={"require": ["sub", "exp", "tenant_id", "password_version", "purpose"]},
            )
            if claims["purpose"] != _PASSWORD_RESET_PURPOSE:
                raise PasswordResetLinkInvalid()
            return PasswordResetTokenClaims(
                account_id=UUID(claims["sub"]),
                tenant_id=UUID(claims["tenant_id"]),
                password_version=int(claims["password_version"]),
            )
        except (jwt.PyJWTError, KeyError, ValueError, TypeError) as error:
            raise PasswordResetLinkInvalid() from error
