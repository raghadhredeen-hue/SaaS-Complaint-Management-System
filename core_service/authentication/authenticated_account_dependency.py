"""FastAPI dependencies that give routes the `AuthenticatedAccount` and check what it may do.

`require_complaint_visible_to_account` applies `complaint_visibility_scope.py` to the
`{complaint_id}` of the path, before any action on that complaint.

`get_authenticated_account` verifies the bearer token, then reads the account
from the tenant database the token names: an inactive account is refused, so is a
token issued before the account's last password reset (FR-27), and
the account type (so the permissions) always comes from the database, never
from the token. The permission codes come from `AccountPermissionCodes`: for an
employee, those of their role (FR-07) plus the codes the tenant admin delegated to them.
"""

from collections.abc import Callable
from uuid import UUID

from fastapi import Depends

from core_service.authentication.access_token_dependency import get_access_token_claims
from core_service.authentication.access_token_issuance import AccessTokenClaims
from core_service.authentication.account_permission_codes import AccountPermissionCodes
from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.authentication_dependencies import (
    get_account_permission_codes,
    get_active_user_account_reader,
    get_complaint_visibility_check,
)
from core_service.authentication.authentication_domain_errors import (
    AccountLacksPermission,
    AuthenticationRequired,
)
from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityCheck
from core_service.authentication.permission_catalog import PermissionCode
from core_service.repositories.authentication.user_account_repository_protocols import ActiveUserAccountReader


def get_authenticated_account(
    access_token_claims: AccessTokenClaims | None = Depends(get_access_token_claims),
    active_user_account_reader: ActiveUserAccountReader = Depends(get_active_user_account_reader),
    account_permission_codes: AccountPermissionCodes = Depends(get_account_permission_codes),
) -> AuthenticatedAccount:
    if access_token_claims is None:
        raise AuthenticationRequired()
    user_account = active_user_account_reader.find_active_user_account(access_token_claims.account_id)
    if user_account is None or user_account.password_version != access_token_claims.password_version:
        raise AuthenticationRequired()  # deactivated, or logged out everywhere by a password reset
    return AuthenticatedAccount(
        account_id=user_account.user_account_id,
        account_type=user_account.account_type,
        permission_codes=account_permission_codes.of(user_account),
        department_id=user_account.department_id,
    )


def require_permission(permission_code: PermissionCode) -> Callable[..., AuthenticatedAccount]:
    def ensure_account_has_permission(
        account: AuthenticatedAccount = Depends(get_authenticated_account),
    ) -> AuthenticatedAccount:
        if not account.has_permission(permission_code):
            raise AccountLacksPermission(permission_code)
        return account

    return ensure_account_has_permission


def require_tenant_staff_account(
    account: AuthenticatedAccount = Depends(get_authenticated_account),
) -> AuthenticatedAccount:
    if account.is_customer:
        raise AccountLacksPermission()
    return account


def require_customer_account(
    account: AuthenticatedAccount = Depends(get_authenticated_account),
) -> AuthenticatedAccount:
    if not account.is_customer:
        raise AccountLacksPermission()
    return account


def require_complaint_visible_to_account(
    complaint_id: UUID,
    account: AuthenticatedAccount = Depends(get_authenticated_account),
    complaint_visibility_check: ComplaintVisibilityCheck = Depends(get_complaint_visibility_check),
) -> None:
    """A complaint outside the account's scope answers 404, exactly like a complaint that does not exist."""
    complaint_visibility_check.ensure_account_may_view_complaint(account, complaint_id)
