"""`PasswordChange`: an account that knows its password replaces it (FR-27, from the profile).

The current password is checked first (`CurrentPasswordIncorrect`). Saving raises the account's
password version in one guarded statement, like a reset: every access token issued before stops
working, so the account is logged out on its other devices. This device gets a new access token
for the new version and stays logged in (team decision, 21/11/2026).
"""

from uuid import UUID

from core_service.authentication.access_token_issuance import AccessTokenIssuance
from core_service.authentication.authentication_domain_errors import (
    AuthenticationRequired,
    CurrentPasswordIncorrect,
)
from core_service.authentication.password_hashing import hash_password, password_matches
from core_service.repositories.authentication.user_account_repository_protocols import (
    UserAccountCredentialsReader,
    UserAccountPasswordWriter,
)


class PasswordChange:
    def __init__(
        self,
        user_account_credentials_reader: UserAccountCredentialsReader,
        user_account_password_writer: UserAccountPasswordWriter,
        access_token_issuance: AccessTokenIssuance,
    ) -> None:
        self._credentials_reader = user_account_credentials_reader
        self._password_writer = user_account_password_writer
        self._access_token_issuance = access_token_issuance

    def change_password(self, account_id: UUID, current_password: str, new_password: str, tenant_id: UUID) -> str:
        """Returns the new access token of this device."""
        credentials = self._credentials_reader.find_credentials_by_account_id(account_id)
        if credentials is None or not credentials.user_account.is_active:
            raise AuthenticationRequired()
        if not password_matches(current_password, credentials.password_hash):
            raise CurrentPasswordIncorrect()
        version = credentials.user_account.password_version
        if not self._password_writer.replace_password(account_id, version, hash_password(new_password)):
            raise AuthenticationRequired()  # changed or reset at the same moment elsewhere: log in again
        return self._access_token_issuance.issue_access_token(account_id, tenant_id, version + 1)
