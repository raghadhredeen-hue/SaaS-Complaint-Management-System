"""The tenant admin creates and edits employee accounts (FR-06), each with one role (FR-07).

- A new employee is active at once, in an active department, with a role of the tenant and a password
  nobody knows; they get a "set your password" link valid for 72 hours, which works once, through the
  password reset flow.
- The email is free in the tenant (any account type, any case), and never changes.
- An edit changes the name, the department, the role or the language; the same values record nothing.
"""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse
from uuid import uuid4

import pytest

from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_domain_errors import (
    EmailAddressInvalid,
    EmailAlreadyRegistered,
    EmployeeAccountNotFound,
    EmployeeDepartmentNotAssignable,
    EmployeeRoleNotAssignable,
    PasswordResetLinkInvalid,
)
from core_service.authentication.authentication_domain_events import (
    EmployeeAccountCreated,
    EmployeeAccountRevised,
)
from core_service.authentication.password_hashing import password_matches
from core_service.authentication.password_reset import PasswordReset
from core_service.authentication.password_reset_token_issuance import PasswordResetTokenIssuance
from core_service.authentication.permission_catalog import PermissionCode
from core_service.authentication.user_accounts.employee_account_management import (
    EMPLOYEE_INVITATION_LINK_LIFETIME,
    EmployeeAccountForm,
    EmployeeAccountManagement,
)
from core_service.authentication.user_accounts.user_account import InterfaceLanguage, UserAccount
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.tenant_setup.department import Department
from core_service.tests.in_memory_repositories.in_memory_department_repository import InMemoryDepartmentRepository
from core_service.tests.in_memory_repositories.in_memory_password_reset_request_repository import (
    InMemoryPasswordResetRequestRepository,
)
from core_service.tests.in_memory_repositories.in_memory_role_repository import (
    DEFAULT_ROLE_ID,
    InMemoryRoleRepository,
    default_role,
    new_role,
)
from core_service.tests.in_memory_repositories.in_memory_user_account_and_delegation_repositories import (
    InMemoryUserAccountRepository,
)

SIGNING_KEY = "test-signing-key-with-at-least-32-characters"
TENANT_ID, ADMIN_ID = uuid4(), uuid4()
BILLING = Department(uuid4(), "الفوترة", "Billing", "", True)
SUPPORT = Department(uuid4(), "الدعم الفني", "Technical support", "", True)
CLOSED = Department(uuid4(), "قسم مغلق", "Closed department", "", False)
CUSTOMER = UserAccount(uuid4(), "Taken@North.test", "زبون", AccountType.CUSTOMER, InterfaceLanguage.ARABIC, True)
ADMIN = UserAccount(ADMIN_ID, "admin@north.test", "مدير", AccountType.TENANT_ADMIN, InterfaceLanguage.ARABIC, True)
CLOSING_ONLY = new_role("مغلق الشكاوى", "Closer", PermissionCode.COMPLAINT_STATUS_TRANSITIONS_RECORD)


def _set_password_url(token: str) -> str:
    return f"https://north.example/password-reset/confirm?tenant=north&token={token}&welcome=1"


class EmployeeBench:
    def __init__(self, invitation_issued_at: datetime | None = None) -> None:
        self.accounts = InMemoryUserAccountRepository([CUSTOMER, ADMIN])
        self.departments = InMemoryDepartmentRepository([BILLING, SUPPORT, CLOSED])
        self.roles = InMemoryRoleRepository([default_role(), CLOSING_ONLY], self.accounts)
        self.created: list[EmployeeAccountCreated] = []
        self.revised: list[EmployeeAccountRevised] = []
        subscriptions = DomainEventSubscriptions()
        subscriptions.subscribe_in_transaction(EmployeeAccountCreated, self.created.append)
        subscriptions.subscribe_in_transaction(EmployeeAccountRevised, self.revised.append)
        issued_at = invitation_issued_at or datetime.now(UTC)
        self.invitation_tokens = PasswordResetTokenIssuance(SIGNING_KEY, EMPLOYEE_INVITATION_LINK_LIFETIME, lambda: issued_at)
        self.management = EmployeeAccountManagement(
            self.accounts, self.accounts, self.accounts, self.departments, self.roles, self.invitation_tokens,
            DomainEventDispatcher(subscriptions), _set_password_url,
        )

    def create(self, **changes) -> UserAccount:
        values = {"display_name": "  سارة   الأحمد ", "email": " sara@north.test ", "department_id": BILLING.department_id,
                  "role_id": DEFAULT_ROLE_ID, "preferred_language": InterfaceLanguage.ENGLISH}
        return self.management.create_employee_account(EmployeeAccountForm(**{**values, **changes}), ADMIN_ID, TENANT_ID)

    def password_reset(self) -> PasswordReset:
        """The forgotten password flow, as wired in production: its own 30-minute issuance verifies the token."""
        return PasswordReset(
            self.accounts, self.accounts, self.accounts, InMemoryPasswordResetRequestRepository(),
            PasswordResetTokenIssuance(SIGNING_KEY), DomainEventDispatcher(DomainEventSubscriptions()), lambda token: token,
        )


def _token_in(url: str) -> str:
    return parse_qs(urlparse(url).query)["token"][0]


def test_a_new_employee_is_active_in_their_department_with_their_role_and_gets_a_link_valid_72_hours() -> None:
    bench = EmployeeBench()

    account = bench.create()

    assert (account.email, account.display_name, account.account_type, account.is_active, account.department_id) == (
        "sara@north.test", "سارة الأحمد", AccountType.TENANT_EMPLOYEE, True, BILLING.department_id
    )
    assert account.role_id == DEFAULT_ROLE_ID and bench.created[0].role_id == DEFAULT_ROLE_ID
    assert bench.created[0].audited_values()["role_id"] == str(DEFAULT_ROLE_ID)
    assert account.preferred_language is InterfaceLanguage.ENGLISH and account.phone_number is None
    [created] = bench.created
    assert (created.employee_account_id, created.email, created.display_name, created.department_id) == (
        account.user_account_id, "sara@north.test", "سارة الأحمد", BILLING.department_id
    )
    assert (created.created_by_account_id, created.preferred_language, created.link_lifetime_hours) == (
        ADMIN_ID, InterfaceLanguage.ENGLISH, 72
    )
    assert created.set_password_url.endswith("&welcome=1")
    claims = bench.invitation_tokens.verify_password_reset_token(_token_in(created.set_password_url))
    assert (claims.account_id, claims.tenant_id, claims.password_version) == (account.user_account_id, TENANT_ID, 1)


def test_nobody_knows_the_first_password() -> None:
    bench = EmployeeBench()

    account = bench.create()

    stored_hash = bench.accounts.password_hashes[account.user_account_id]
    assert stored_hash.startswith("scrypt$")
    assert not any(password_matches(guess, stored_hash) for guess in ("", "sara@north.test", "password", "12345678"))


def test_the_link_sets_the_password_once_through_the_password_reset_flow() -> None:
    bench = EmployeeBench()
    account = bench.create()
    token = _token_in(bench.created[0].set_password_url)

    bench.password_reset().reset_password(token, "sara-password-1", TENANT_ID)

    assert password_matches("sara-password-1", bench.accounts.password_hashes[account.user_account_id])
    with pytest.raises(PasswordResetLinkInvalid):
        bench.password_reset().reset_password(token, "another-password-1", TENANT_ID)


@pytest.mark.parametrize(("hours_ago", "still_valid"), [(71, True), (73, False)], ids=["after_71_hours", "after_73_hours"])
def test_the_link_lasts_72_hours(hours_ago, still_valid) -> None:
    bench = EmployeeBench(invitation_issued_at=datetime.now(UTC) - timedelta(hours=hours_ago))
    bench.create()
    token = _token_in(bench.created[0].set_password_url)

    if still_valid:
        bench.password_reset().reset_password(token, "sara-password-1", TENANT_ID)
    else:
        with pytest.raises(PasswordResetLinkInvalid):
            bench.password_reset().reset_password(token, "sara-password-1", TENANT_ID)


def test_an_email_used_by_any_account_of_the_tenant_is_refused_whatever_its_case() -> None:
    bench = EmployeeBench()

    with pytest.raises(EmailAlreadyRegistered):
        bench.create(email="taken@NORTH.test")

    assert len(bench.accounts.accounts) == 2 and bench.created == []


@pytest.mark.parametrize(
    ("changes", "error"),
    [({"email": "sara-at-north"}, EmailAddressInvalid),
     ({"department_id": CLOSED.department_id}, EmployeeDepartmentNotAssignable),
     ({"department_id": uuid4()}, EmployeeDepartmentNotAssignable),
     ({"role_id": uuid4()}, EmployeeRoleNotAssignable)],
    ids=["email_without_at", "inactive_department", "unknown_department", "unknown_role"],
)
def test_an_invalid_email_department_or_role_creates_nothing(changes, error) -> None:
    bench = EmployeeBench()

    with pytest.raises(error):
        bench.create(**changes)

    assert len(bench.accounts.accounts) == 2 and bench.created == []


def test_an_edit_changes_the_name_the_department_and_the_language_never_the_email() -> None:
    bench = EmployeeBench()
    account = bench.create()

    revised = bench.management.revise_employee_account(
        account.user_account_id,
        {"display_name": " سارة  أحمد ", "department_id": SUPPORT.department_id, "preferred_language": InterfaceLanguage.ARABIC},
        ADMIN_ID,
    )

    assert revised == replace(account, display_name="سارة أحمد", department_id=SUPPORT.department_id,
                              preferred_language=InterfaceLanguage.ARABIC)
    assert bench.accounts.accounts[account.user_account_id] == revised
    assert bench.revised == [EmployeeAccountRevised(account.user_account_id, ADMIN_ID, {
        "display_name": "سارة أحمد", "department_id": str(SUPPORT.department_id), "preferred_language": "ar",
    })]


def test_an_edit_moves_the_employee_to_another_role_of_the_tenant_only() -> None:
    bench = EmployeeBench()
    account = bench.create()

    revised = bench.management.revise_employee_account(account.user_account_id, {"role_id": CLOSING_ONLY.role_id}, ADMIN_ID)
    with pytest.raises(EmployeeRoleNotAssignable):
        bench.management.revise_employee_account(account.user_account_id, {"role_id": uuid4()}, ADMIN_ID)

    assert revised.role_id == CLOSING_ONLY.role_id
    assert bench.accounts.accounts[account.user_account_id].role_id == CLOSING_ONLY.role_id
    assert [event.changed_values for event in bench.revised] == [{"role_id": str(CLOSING_ONLY.role_id)}]


def test_an_edit_records_only_the_changed_fields_and_the_same_values_record_nothing() -> None:
    bench = EmployeeBench()
    account = bench.create()

    bench.management.revise_employee_account(account.user_account_id, {"display_name": "سارة الأحمد"}, ADMIN_ID)
    bench.management.revise_employee_account(account.user_account_id, {"preferred_language": InterfaceLanguage.ARABIC}, ADMIN_ID)

    assert [event.changed_values for event in bench.revised] == [{"preferred_language": "ar"}]


def test_an_employee_keeps_a_department_that_was_closed_later_until_it_is_changed() -> None:
    bench = EmployeeBench()
    account = bench.create()
    bench.departments.save_department(replace(BILLING, is_active=False))

    bench.management.revise_employee_account(account.user_account_id, {"display_name": "سارة أحمد"}, ADMIN_ID)
    with pytest.raises(EmployeeDepartmentNotAssignable):
        bench.management.revise_employee_account(account.user_account_id, {"department_id": CLOSED.department_id}, ADMIN_ID)

    assert bench.accounts.accounts[account.user_account_id].department_id == BILLING.department_id


@pytest.mark.parametrize("account_id", [ADMIN_ID, CUSTOMER.user_account_id, uuid4()], ids=["admin", "customer", "unknown"])
def test_only_an_employee_account_is_edited_here(account_id) -> None:
    bench = EmployeeBench()

    with pytest.raises(EmployeeAccountNotFound):
        bench.management.revise_employee_account(account_id, {"display_name": "اسم آخر"}, ADMIN_ID)

    assert bench.revised == []


def test_an_employee_past_the_plan_limit_is_refused_and_nothing_is_added() -> None:
    from core_service.subscription_limits.subscription_plan import SubscriptionPlanLimit
    from core_service.platform_administration.platform_administration_domain_errors import ActiveEmployeeAccountLimitReached
    from core_service.subscription_limits.subscription_limit_enforcement import SubscriptionLimitEnforcement
    from core_service.tests.subscription_limits.test_subscription_limit_enforcement import CountingCounter

    bench = EmployeeBench()
    bench.management = EmployeeAccountManagement(
        bench.accounts, bench.accounts, bench.accounts, bench.departments, bench.roles, bench.invitation_tokens,
        DomainEventDispatcher(DomainEventSubscriptions()), _set_password_url,
        subscription_limit_enforcement=SubscriptionLimitEnforcement(CountingCounter(employees=3), lambda: "Asia/Damascus"),
        plan_limit=SubscriptionPlanLimit(3, None),
    )
    accounts_before = len(bench.accounts.accounts)
    with pytest.raises(ActiveEmployeeAccountLimitReached):
        bench.create()
    assert len(bench.accounts.accounts) == accounts_before
