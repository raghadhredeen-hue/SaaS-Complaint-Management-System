"""Password recovery (FR-27): a one-time link by email, the same answer for unknown emails, and a log-out everywhere."""

from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse
from uuid import uuid4

import pytest

from core_service.authentication.access_token_issuance import AccessTokenClaims, AccessTokenIssuance
from core_service.authentication.account_permission_codes import AccountPermissionCodes
from core_service.authentication.account_type import AccountType
from core_service.authentication.authenticated_account_dependency import get_authenticated_account
from core_service.authentication.authentication_domain_errors import (
    AuthenticationRequired,
    PasswordResetLinkInvalid,
    PasswordResetRequestsLimitReached,
)
from core_service.authentication.authentication_domain_events import PasswordResetRequested
from core_service.authentication.password_hashing import hash_password, password_matches
from core_service.authentication.password_reset import PasswordReset
from core_service.authentication.password_reset_token_issuance import PasswordResetTokenIssuance
from core_service.authentication.user_accounts.user_account import InterfaceLanguage, UserAccount
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.tests.in_memory_repositories.in_memory_password_reset_request_repository import (
    InMemoryPasswordResetRequestRepository,
)
from core_service.tests.in_memory_repositories.in_memory_role_repository import InMemoryRoleRepository
from core_service.tests.in_memory_repositories.in_memory_user_account_and_delegation_repositories import (
    InMemoryPermissionDelegationRepository,
    InMemoryUserAccountRepository,
)


def _permission_codes() -> AccountPermissionCodes:
    return AccountPermissionCodes(InMemoryPermissionDelegationRepository(), InMemoryRoleRepository())


SIGNING_KEY = "test-signing-key-with-at-least-32-characters"
TENANT_ID = uuid4()
ACCOUNT_ID = uuid4()


def _account(is_active: bool = True) -> UserAccount:
    return UserAccount(ACCOUNT_ID, "customer@north.test", "زبون", AccountType.CUSTOMER, InterfaceLanguage.ARABIC, is_active)


class PasswordResetBench:
    """A password reset with in-memory accounts and request log, and a clock the test moves (`self.now`)."""

    def __init__(self, account: UserAccount, now: datetime | None = None) -> None:
        self.now = now or datetime.now(UTC)
        self.accounts = InMemoryUserAccountRepository([account], {account.user_account_id: hash_password("old-password")})
        self.requests = InMemoryPasswordResetRequestRepository()
        self.token_issuance = PasswordResetTokenIssuance(SIGNING_KEY, current_time=lambda: self.now)
        self.requested: list[PasswordResetRequested] = []
        subscriptions = DomainEventSubscriptions()
        subscriptions.subscribe_in_transaction(PasswordResetRequested, self.requested.append)
        self.password_reset = PasswordReset(
            self.accounts, self.accounts, self.accounts, self.requests, self.token_issuance, DomainEventDispatcher(subscriptions),
            lambda token, portal: f"https://north-telecom.example/password-reset/confirm?tenant=north-telecom&token={token}&portal={portal}",
            current_time=lambda: self.now,
        )

    def token_from_the_email(self) -> str:
        return parse_qs(urlparse(self.requested[-1].password_reset_url).query)["token"][0]


def test_an_active_account_is_sent_a_link_for_itself_valid_30_minutes() -> None:
    bench = PasswordResetBench(_account())

    bench.password_reset.request_password_reset(" CUSTOMER@north.test ", TENANT_ID)

    [requested] = bench.requested
    assert (requested.account_id, requested.email, requested.link_lifetime_minutes) == (ACCOUNT_ID, "customer@north.test", 30)
    claims = bench.token_issuance.verify_password_reset_token(bench.token_from_the_email())
    assert (claims.account_id, claims.tenant_id, claims.password_version) == (ACCOUNT_ID, TENANT_ID, 1)


@pytest.mark.parametrize(("email", "is_active"), [("nobody@north.test", True), ("customer@north.test", False)],
                         ids=["unknown_email", "inactive_account"])
def test_no_link_is_sent_and_nothing_tells_why(email, is_active) -> None:
    bench = PasswordResetBench(_account(is_active))

    bench.password_reset.request_password_reset(email, TENANT_ID)  # no error either

    assert bench.requested == []


def test_the_link_sets_the_new_password_once() -> None:
    bench = PasswordResetBench(_account())
    bench.password_reset.request_password_reset("customer@north.test", TENANT_ID)
    token = bench.token_from_the_email()

    bench.password_reset.reset_password(token, "new-password-1", TENANT_ID)

    assert password_matches("new-password-1", bench.accounts.password_hashes[ACCOUNT_ID])
    assert bench.accounts.accounts[ACCOUNT_ID].password_version == 2
    with pytest.raises(PasswordResetLinkInvalid):
        bench.password_reset.reset_password(token, "another-password", TENANT_ID)
    assert password_matches("new-password-1", bench.accounts.password_hashes[ACCOUNT_ID])


def test_an_expired_link_is_refused() -> None:
    bench = PasswordResetBench(_account(), now=datetime.now(UTC) - timedelta(minutes=31))
    bench.password_reset.request_password_reset("customer@north.test", TENANT_ID)

    with pytest.raises(PasswordResetLinkInvalid):
        PasswordResetBench(_account()).password_reset.reset_password(bench.token_from_the_email(), "new-password-1", TENANT_ID)


def test_a_link_of_another_tenant_or_of_a_deactivated_account_is_refused() -> None:
    bench = PasswordResetBench(_account())
    bench.password_reset.request_password_reset("customer@north.test", TENANT_ID)
    token = bench.token_from_the_email()

    with pytest.raises(PasswordResetLinkInvalid):
        bench.password_reset.reset_password(token, "new-password-1", uuid4())
    bench.accounts.accounts[ACCOUNT_ID] = _account(is_active=False)
    with pytest.raises(PasswordResetLinkInvalid):
        bench.password_reset.reset_password(token, "new-password-1", TENANT_ID)


def test_a_reset_link_is_never_an_access_token_and_an_access_token_is_never_a_reset_link() -> None:
    access_tokens = AccessTokenIssuance(SIGNING_KEY, timedelta(hours=8))
    reset_tokens = PasswordResetTokenIssuance(SIGNING_KEY)

    with pytest.raises(AuthenticationRequired):
        access_tokens.verify_access_token(reset_tokens.issue_password_reset_token(ACCOUNT_ID, TENANT_ID, 1))
    with pytest.raises(PasswordResetLinkInvalid):
        reset_tokens.verify_password_reset_token(access_tokens.issue_access_token(ACCOUNT_ID, TENANT_ID, 1))


def test_after_a_reset_older_access_tokens_no_longer_authenticate() -> None:
    accounts = InMemoryUserAccountRepository([_account()])
    issued_before_the_reset = AccessTokenClaims(ACCOUNT_ID, TENANT_ID, password_version=1)
    get_authenticated_account(issued_before_the_reset, accounts, _permission_codes())

    assert accounts.replace_password(ACCOUNT_ID, 1, hash_password("new-password-1"))

    with pytest.raises(AuthenticationRequired):
        get_authenticated_account(issued_before_the_reset, accounts, _permission_codes())
    issued_after_the_reset = AccessTokenClaims(ACCOUNT_ID, TENANT_ID, password_version=2)
    assert get_authenticated_account(issued_after_the_reset, accounts, _permission_codes()).account_id == ACCOUNT_ID


def test_the_second_link_waits_two_minutes_then_the_next_waits_24_hours_after_it() -> None:
    bench = PasswordResetBench(_account())
    first = bench.password_reset.request_password_reset("customer@north.test", TENANT_ID)
    assert (first.next_request_allowed_at - bench.now, first.links_left) == (timedelta(minutes=2), 1)

    bench.now += timedelta(minutes=1)
    with pytest.raises(PasswordResetRequestsLimitReached) as too_soon:
        bench.password_reset.request_password_reset("customer@north.test", TENANT_ID)
    assert too_soon.value.details["links_left"] == 1

    bench.now += timedelta(minutes=1)  # "I did not get any email", two minutes after the first
    second = bench.password_reset.request_password_reset("customer@north.test", TENANT_ID)
    assert (second.next_request_allowed_at, second.links_left) == (bench.now + timedelta(hours=24), 0)
    assert len(bench.requested) == 2

    bench.now += timedelta(hours=23, minutes=59)
    with pytest.raises(PasswordResetRequestsLimitReached):
        bench.password_reset.request_password_reset("customer@north.test", TENANT_ID)
    bench.now += timedelta(minutes=1)
    assert bench.password_reset.request_password_reset("customer@north.test", TENANT_ID).links_left == 1
    assert len(bench.requested) == 3


def test_an_unknown_email_is_limited_exactly_like_a_known_one() -> None:
    bench = PasswordResetBench(_account())
    answers = []
    for email in ("customer@north.test", "nobody@north.test"):
        answers.append(bench.password_reset.request_password_reset(email, TENANT_ID))
        with pytest.raises(PasswordResetRequestsLimitReached) as refused:
            bench.password_reset.request_password_reset(email, TENANT_ID)
        answers.append(dict(refused.value.details))

    assert answers[0] == answers[2] and answers[1] == answers[3]
    assert len(bench.requested) == 1  # only the account received a link


def test_the_log_keeps_a_digest_not_the_address() -> None:
    bench = PasswordResetBench(_account())
    bench.password_reset.request_password_reset(" Customer@North.test ", TENANT_ID)

    [request] = bench.requests.requests
    assert "@" not in request.requested_email_digest and len(request.requested_email_digest) == 64
    assert bench.requests.locked_digests == [request.requested_email_digest]


def test_the_reset_link_names_the_portal_of_the_account() -> None:
    employee = UserAccount(uuid4(), "employee@north.test", "موظف", AccountType.TENANT_EMPLOYEE, InterfaceLanguage.ARABIC, True)
    bench = PasswordResetBench(employee)

    bench.password_reset.request_password_reset("employee@north.test", TENANT_ID)

    assert parse_qs(urlparse(bench.requested[-1].password_reset_url).query)["portal"] == ["employees"]
