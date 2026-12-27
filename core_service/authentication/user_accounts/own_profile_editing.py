"""`OwnProfileEditor`: an account changes its own name, phone number and preferred language (FR-26, FR-28).

Every account type may, for itself only. The email is the login name and is not changed here.
Only the fields given change: the language switch of the interface sends the language alone
(it is kept per account, NFR-I3), the profile page sends all three. An empty phone number clears it.
"""

from dataclasses import dataclass
from uuid import UUID

from core_service.authentication.authentication_domain_errors import AuthenticationRequired
from core_service.authentication.user_accounts.user_account import (
    InterfaceLanguage,
    UserAccount,
    cleaned_phone_number,
)
from core_service.repositories.authentication.user_account_repository_protocols import (
    ActiveUserAccountReader,
    UserAccountProfileWriter,
)


@dataclass(frozen=True, slots=True)
class OwnProfileChanges:
    """None leaves a field as it is; `phone_number=""` clears the number."""

    display_name: str | None = None
    phone_number: str | None = None
    preferred_language: InterfaceLanguage | None = None


class OwnProfileEditor:
    def __init__(self, active_user_account_reader: ActiveUserAccountReader, user_account_profile_writer: UserAccountProfileWriter) -> None:
        self._active_account_reader = active_user_account_reader
        self._profile_writer = user_account_profile_writer

    def revise_own_profile(self, account_id: UUID, changes: OwnProfileChanges) -> UserAccount:
        account = self._active_account_reader.find_active_user_account(account_id)
        if account is None:
            raise AuthenticationRequired()
        return self._profile_writer.save_profile(
            account_id,
            " ".join(changes.display_name.split()) if changes.display_name is not None else account.display_name,
            cleaned_phone_number(changes.phone_number) if changes.phone_number is not None else account.phone_number,
            changes.preferred_language or account.preferred_language,
        )
