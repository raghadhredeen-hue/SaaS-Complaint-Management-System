"""`SuperAdminLogin`: a super admin's email and password in, platform token out (FR-01, FR-25).

As for tenant accounts, every refusal looks the same (`LoginRefused`), and an unknown
email still costs one password check, and five wrong passwords in a row make the email's
logins wait 15 minutes (`login_attempt_limit.py`, step 21). The token is a platform token:
no tenant route accepts it, and no platform route accepts a tenant's.
"""

from dataclasses import dataclass
from typing import NoReturn

from core_service.authentication.access_token_issuance import AccessTokenIssuance
from core_service.authentication.authentication_domain_errors import LoginRefused
from core_service.authentication.login_attempt_limit import LoginAttemptLimit
from core_service.authentication.password_hashing import hash_password, password_matches
from core_service.authentication.super_admin_account import SuperAdminAccount
from core_service.repositories.directory_db.super_admin_account_repository import SuperAdminCredentialsReader

_UNKNOWN_EMAIL_PASSWORD_HASH = hash_password("unknown-super-admin-placeholder")


@dataclass(frozen=True, slots=True)
class PlatformLoginResult:
    access_token: str
    super_admin_account: SuperAdminAccount


class SuperAdminLogin:
    def __init__(
        self,
        credentials_reader: SuperAdminCredentialsReader,
        access_token_issuance: AccessTokenIssuance,
        login_attempt_limit: LoginAttemptLimit,
    ) -> None:
        self._credentials_reader = credentials_reader
        self._access_token_issuance = access_token_issuance
        self._login_attempt_limit = login_attempt_limit

    def log_in(self, email: str, password: str) -> PlatformLoginResult:
        self._login_attempt_limit.ensure_not_locked(email)
        credentials = self._credentials_reader.find_super_admin_credentials_by_email(email)
        if credentials is None:
            password_matches(password, _UNKNOWN_EMAIL_PASSWORD_HASH)
            self._refuse(email)
        if not password_matches(password, credentials.password_hash):
            self._refuse(email)
        self._login_attempt_limit.record_success(email)
        account = credentials.super_admin_account
        return PlatformLoginResult(
            self._access_token_issuance.issue_platform_access_token(account.super_admin_account_id, account.password_version),
            account,
        )

    def _refuse(self, email: str) -> NoReturn:
        self._login_attempt_limit.record_failure(email)  # raises instead when this failure locks the email
        raise LoginRefused()
