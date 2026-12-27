"""`UserAccountLogin`: email and password in, access token out (FR-25).

Every refusal looks the same (`LoginRefused`), and an unknown email still
costs one password check, so neither the answer nor its timing tells whether
an email exists. A login page may name itself (`login_portal.py`): a verified account of another type is refused
with its own page, and that refusal neither adds to nor clears the failed-attempt count.
"""

from dataclasses import dataclass
from typing import NoReturn
from uuid import UUID

from core_service.authentication.access_token_issuance import AccessTokenIssuance
from core_service.authentication.authentication_domain_errors import LoginPortalMismatch, LoginRefused
from core_service.authentication.login_attempt_limit import LoginAttemptLimit
from core_service.authentication.login_portal import LoginPortal, login_portal_of
from core_service.authentication.password_hashing import hash_password, password_matches
from core_service.authentication.user_accounts.user_account import UserAccount
from core_service.repositories.authentication.user_account_repository_protocols import (
    UserAccountCredentialsReader,
)

_UNKNOWN_EMAIL_PASSWORD_HASH = hash_password("unknown-email-placeholder")


@dataclass(frozen=True, slots=True)
class LoginResult:
    access_token: str
    user_account: UserAccount


class UserAccountLogin:
    def __init__(
        self,
        user_account_credentials_reader: UserAccountCredentialsReader,
        access_token_issuance: AccessTokenIssuance,
        login_attempt_limit: LoginAttemptLimit,
    ) -> None:
        self._user_account_credentials_reader = user_account_credentials_reader
        self._access_token_issuance = access_token_issuance
        self._login_attempt_limit = login_attempt_limit

    def log_in(self, email: str, password: str, tenant_id: UUID, login_portal: LoginPortal | None = None) -> LoginResult:
        self._login_attempt_limit.ensure_not_locked(email)
        credentials = self._user_account_credentials_reader.find_credentials_by_email(email)
        if credentials is None:
            password_matches(password, _UNKNOWN_EMAIL_PASSWORD_HASH)
            self._refuse(email)
        if not password_matches(password, credentials.password_hash) or not credentials.user_account.is_active:
            self._refuse(email)
        account = credentials.user_account
        if login_portal is not None and login_portal_of(account.account_type) is not login_portal:
            raise LoginPortalMismatch(login_portal_of(account.account_type))
        self._login_attempt_limit.record_success(email)
        return LoginResult(
            access_token=self._access_token_issuance.issue_access_token(
                account.user_account_id, tenant_id, account.password_version
            ),
            user_account=account,
        )

    def _refuse(self, email: str) -> NoReturn:
        self._login_attempt_limit.record_failure(email)  # raises instead when this failure locks the email
        raise LoginRefused()
