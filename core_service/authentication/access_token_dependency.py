"""`get_access_token_claims`: the claims of the bearer token, or None when the request carries none.

Kept apart from `authenticated_account_dependency.py` because the Tenant
Resolver needs the tenant claim before any tenant database session exists.
"""

from fastapi import Request

from core_service.authentication.access_token_issuance import (
    AccessTokenClaims,
    AccessTokenIssuance,
)
from core_service.authentication.authentication_domain_errors import AuthenticationRequired


def get_access_token_issuance(request: Request) -> AccessTokenIssuance:
    return request.app.state.access_token_issuance


def bearer_token_of(request: Request) -> str | None:
    """The token of `Authorization: Bearer ...`, or None without the header. Raises `AuthenticationRequired` when malformed."""
    authorization = request.headers.get("Authorization")
    if authorization is None:
        return None
    scheme, _, access_token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not access_token:
        raise AuthenticationRequired()
    return access_token


def get_access_token_claims(request: Request) -> AccessTokenClaims | None:
    access_token = bearer_token_of(request)
    return get_access_token_issuance(request).verify_access_token(access_token) if access_token is not None else None
