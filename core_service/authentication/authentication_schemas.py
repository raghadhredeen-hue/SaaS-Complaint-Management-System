"""Request and response shapes (DTOs) of authentication (FR-25), self-registration (FR-38) and the own profile (FR-26, FR-27)."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints

from core_service.authentication.account_type import AccountType
from core_service.authentication.login_portal import LoginPortal
from core_service.authentication.password_reset_request_limit import PasswordResetLinkAllowance
from core_service.authentication.permission_catalog import PermissionCode
from core_service.authentication.user_account_login import LoginResult
from core_service.authentication.user_accounts.user_account import (
    MAXIMUM_DISPLAY_NAME_LENGTH,
    MAXIMUM_EMAIL_LENGTH,
    MAXIMUM_PASSWORD_LENGTH,
    MINIMUM_PASSWORD_LENGTH,
    InterfaceLanguage,
    UserAccount,
)

# Longer than any token the server issues; it only stops absurd bodies.
MAXIMUM_PASSWORD_RESET_TOKEN_LENGTH = 2000
# Room for extra spaces before the number is cleaned; the stored number is checked by `cleaned_phone_number`.
MAXIMUM_TYPED_PHONE_NUMBER_LENGTH = 60

DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAXIMUM_DISPLAY_NAME_LENGTH)]
TypedEmail = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=MAXIMUM_EMAIL_LENGTH)]
TypedPhoneNumber = Annotated[str, StringConstraints(max_length=MAXIMUM_TYPED_PHONE_NUMBER_LENGTH)]
NewPassword = Annotated[str, StringConstraints(min_length=MINIMUM_PASSWORD_LENGTH, max_length=MAXIMUM_PASSWORD_LENGTH)]


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: TypedEmail
    password: Annotated[str, StringConstraints(min_length=1, max_length=MAXIMUM_PASSWORD_LENGTH)]


class TenantLoginRequest(LoginRequest):
    """The organization's login (`POST /auth/login`): the page may name itself (`login_portal.py`). The platform login does not."""

    login_portal: LoginPortal | None = None


class AuthenticatedAccountResponse(BaseModel):
    """The permission codes let the frontend show only what the account may use; the server still checks each call."""

    account_id: UUID
    account_type: AccountType
    display_name: str
    email: str
    phone_number: str | None
    preferred_language: InterfaceLanguage
    department_id: UUID | None
    permission_codes: list[PermissionCode]

    @classmethod
    def from_user_account(
        cls, account: UserAccount, permission_codes: frozenset[PermissionCode], **extra: object
    ) -> "AuthenticatedAccountResponse":
        return cls(
            **extra,
            account_id=account.user_account_id,
            account_type=account.account_type,
            display_name=account.display_name,
            email=account.email,
            phone_number=account.phone_number,
            preferred_language=account.preferred_language,
            department_id=account.department_id,
            permission_codes=sorted(permission_codes),
        )


class LoginResponse(AuthenticatedAccountResponse):
    access_token: str

    @classmethod
    def from_login_result(cls, login_result: LoginResult, permission_codes: frozenset[PermissionCode]) -> "LoginResponse":
        return cls.from_user_account(login_result.user_account, permission_codes, access_token=login_result.access_token)


class PasswordResetLinkRequest(BaseModel):
    """Asks for a password reset link (FR-27). The answer never says whether the email exists."""

    model_config = ConfigDict(extra="forbid")

    email: TypedEmail


class PasswordResetLinkAllowanceResponse(BaseModel):
    """The same for any address: when the next link may be asked for, and how many are left before the 24-hour wait."""

    next_request_allowed_at: datetime
    links_left: int

    @classmethod
    def from_allowance(cls, allowance: PasswordResetLinkAllowance) -> "PasswordResetLinkAllowanceResponse":
        return cls(next_request_allowed_at=allowance.next_request_allowed_at, links_left=allowance.links_left)


class NewPasswordRequest(BaseModel):
    """Sets a new password with the token of a password reset link (FR-27)."""

    model_config = ConfigDict(extra="forbid")

    password_reset_token: Annotated[str, StringConstraints(min_length=1, max_length=MAXIMUM_PASSWORD_RESET_TOKEN_LENGTH)]
    new_password: NewPassword


class CustomerRegistrationRequest(BaseModel):
    """A customer creates their own account (FR-38). The language is the one the page is shown in."""

    model_config = ConfigDict(extra="forbid")

    display_name: DisplayName
    email: TypedEmail
    phone_number: TypedPhoneNumber = ""
    password: NewPassword
    preferred_language: InterfaceLanguage


class OwnProfileRevisionRequest(BaseModel):
    """Only the fields sent change (FR-26). An empty `phone_number` clears it."""

    model_config = ConfigDict(extra="forbid")

    display_name: DisplayName | None = None
    phone_number: TypedPhoneNumber | None = None
    preferred_language: InterfaceLanguage | None = None


class PasswordChangeRequest(BaseModel):
    """Changes a known password from the profile (FR-27)."""

    model_config = ConfigDict(extra="forbid")

    current_password: Annotated[str, StringConstraints(min_length=1, max_length=MAXIMUM_PASSWORD_LENGTH)]
    new_password: NewPassword


class AccessTokenResponse(BaseModel):
    """The new access token of this device after a password change: the tokens of other devices stop working."""

    access_token: str
