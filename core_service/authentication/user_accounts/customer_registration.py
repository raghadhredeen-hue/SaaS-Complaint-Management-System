"""`CustomerRegistration`: a customer creates their own account in one tenant, then is logged in (FR-38).

Only customers register themselves; tenant employees are created by the tenant admin (FR-06).
The email is not confirmed first (team decision, 21/11/2026): the account works at once, and an
email at the registered address tells its owner that the account was created (`CustomerRegistered`).
An email already used in the tenant, compared without case, is refused (`EmailAlreadyRegistered`),
also when two registrations arrive at once (the unique index decides).
"""

from collections.abc import Callable
from dataclasses import dataclass
from uuid import UUID, uuid4

from core_service.authentication.access_token_issuance import AccessTokenIssuance
from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_domain_errors import (
    EmailAddressInvalid,
    EmailAlreadyRegistered,
)
from core_service.authentication.authentication_domain_events import CustomerRegistered
from core_service.authentication.password_hashing import hash_password
from core_service.authentication.user_account_login import LoginResult
from core_service.authentication.user_accounts.user_account import (
    InterfaceLanguage,
    UserAccount,
    cleaned_phone_number,
    is_plausible_email,
)
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
from core_service.repositories.authentication.user_account_repository_protocols import (
    UserAccountCredentialsReader,
    UserAccountWriter,
)


@dataclass(frozen=True, slots=True)
class CustomerRegistrationForm:
    display_name: str
    email: str
    password: str
    preferred_language: InterfaceLanguage
    phone_number: str = ""


class CustomerRegistration:
    def __init__(
        self,
        user_account_credentials_reader: UserAccountCredentialsReader,
        user_account_writer: UserAccountWriter,
        access_token_issuance: AccessTokenIssuance,
        domain_event_dispatcher: DomainEventDispatcher,
        new_account_id: Callable[[], UUID] = uuid4,
    ) -> None:
        self._credentials_reader = user_account_credentials_reader
        self._account_writer = user_account_writer
        self._access_token_issuance = access_token_issuance
        self._domain_event_dispatcher = domain_event_dispatcher
        self._new_account_id = new_account_id

    def register_customer(self, form: CustomerRegistrationForm, tenant_id: UUID) -> LoginResult:
        email = form.email.strip()
        if not is_plausible_email(email):
            raise EmailAddressInvalid()
        if self._credentials_reader.find_credentials_by_email(email) is not None:
            raise EmailAlreadyRegistered()
        account = UserAccount(
            user_account_id=self._new_account_id(),
            email=email,
            display_name=" ".join(form.display_name.split()),
            account_type=AccountType.CUSTOMER,
            preferred_language=form.preferred_language,
            is_active=True,
            phone_number=cleaned_phone_number(form.phone_number),
        )
        self._account_writer.add_user_account(account, hash_password(form.password))
        self._domain_event_dispatcher.dispatch(
            CustomerRegistered(account.user_account_id, account.email, account.display_name, account.preferred_language)
        )
        return LoginResult(
            access_token=self._access_token_issuance.issue_access_token(
                account.user_account_id, tenant_id, account.password_version
            ),
            user_account=account,
        )
