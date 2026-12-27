"""`PasswordReset`: a forgotten password, replaced through a one-time link sent by email (FR-27).

1. `request_password_reset`: the account's email in. For an active account of
   this tenant, a link with a token valid for 30 minutes is emailed (through the
   email outbox, so a down SMTP server delays it, never loses it). Two links at
   most ("I did not get any email" asks for the second), two minutes apart, then
   24 hours after the last (`password_reset_request_limit.py`). The answer, and
   the limit, are the same whether the email exists or not, so emails cannot be guessed.
2. `reset_password`: the token and the new password in. The token must be
   genuine, unexpired, of this tenant, of an active account, and issued for the
   account's current password version. Saving the password raises that version
   in the same statement, so the link works once, and every access token issued
   before stops working: the account is logged out everywhere.

Changing a known password from the profile is `PasswordChange` (`password_change.py`).
"""

from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID, uuid4

from core_service.authentication.authentication_domain_errors import (
    PasswordResetLinkInvalid,
    PasswordResetRequestsLimitReached,
)
from core_service.authentication.authentication_domain_events import PasswordResetRequested
from core_service.authentication.login_portal import LoginPortal, login_portal_of
from core_service.authentication.password_hashing import hash_password
from core_service.authentication.password_reset_request import (
    PasswordResetRequest,
    requested_email_digest,
)
from core_service.authentication.password_reset_request_limit import (
    MAXIMUM_LINKS_IN_A_ROW,
    PasswordResetLinkAllowance,
    allowance_after,
)
from core_service.authentication.password_reset_token_issuance import PasswordResetTokenIssuance
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
from core_service.repositories.authentication.password_reset_request_repository_protocols import (
    PasswordResetRequestLog,
)
from core_service.repositories.authentication.user_account_repository_protocols import (
    ActiveUserAccountReader,
    UserAccountCredentialsReader,
    UserAccountPasswordWriter,
)


class PasswordReset:
    def __init__(
        self,
        user_account_credentials_reader: UserAccountCredentialsReader,
        active_user_account_reader: ActiveUserAccountReader,
        user_account_password_writer: UserAccountPasswordWriter,
        password_reset_request_log: PasswordResetRequestLog,
        password_reset_token_issuance: PasswordResetTokenIssuance,
        domain_event_dispatcher: DomainEventDispatcher,
        password_reset_url: Callable[[str, LoginPortal], str],
        current_time: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._request_log = password_reset_request_log
        self._current_time = current_time
        self._credentials_reader = user_account_credentials_reader
        self._active_account_reader = active_user_account_reader
        self._password_writer = user_account_password_writer
        self._token_issuance = password_reset_token_issuance
        self._domain_event_dispatcher = domain_event_dispatcher
        self._password_reset_url = password_reset_url

    def request_password_reset(self, email: str, tenant_id: UUID) -> PasswordResetLinkAllowance:
        """What the address may ask for next. Raises `PasswordResetRequestsLimitReached` when it is too soon."""
        digest = requested_email_digest(email)
        self._request_log.lock_requests_for(digest)
        now = self._current_time()
        previous_times = self._request_log.latest_request_times(digest, MAXIMUM_LINKS_IN_A_ROW)
        allowance = allowance_after(previous_times)
        if allowance is not None and now < allowance.next_request_allowed_at:
            raise PasswordResetRequestsLimitReached(allowance.next_request_allowed_at, allowance.links_left)
        self._request_log.record_request(PasswordResetRequest(uuid4(), digest, now))
        self._email_link_if_the_account_is_active(email, tenant_id)
        return allowance_after([now, *previous_times])

    def _email_link_if_the_account_is_active(self, email: str, tenant_id: UUID) -> None:
        credentials = self._credentials_reader.find_credentials_by_email(email)
        if credentials is None or not credentials.user_account.is_active:
            return
        account = credentials.user_account
        token = self._token_issuance.issue_password_reset_token(account.user_account_id, tenant_id, account.password_version)
        self._domain_event_dispatcher.dispatch(
            PasswordResetRequested(
                account_id=account.user_account_id,
                email=account.email,
                display_name=account.display_name,
                preferred_language=account.preferred_language,
                password_reset_url=self._password_reset_url(token, login_portal_of(account.account_type)),
                link_lifetime_minutes=int(self._token_issuance.lifetime.total_seconds() // 60),
            )
        )

    def reset_password(self, password_reset_token: str, new_password: str, tenant_id: UUID) -> None:
        claims = self._token_issuance.verify_password_reset_token(password_reset_token)
        if claims.tenant_id != tenant_id:
            raise PasswordResetLinkInvalid()
        account = self._active_account_reader.find_active_user_account(claims.account_id)
        if account is None or account.password_version != claims.password_version:
            raise PasswordResetLinkInvalid()
        if not self._password_writer.replace_password(account.user_account_id, claims.password_version, hash_password(new_password)):
            raise PasswordResetLinkInvalid()
