"""Plan limits are enforced where accounts are added (D11, R3; step 7b, approach (a)).

The count is taken from the real rows, under a per-tenant lock, in the adding transaction: the employee
past the limit is refused, and "no limit" neither locks nor counts.

Sprint 1 (account management): the active employees limit only. The monthly complaints limit and its tests
return with complaint submission (Sprint 3).
"""

import pytest

from core_service.platform_administration.platform_administration_domain_errors import (
    ActiveEmployeeAccountLimitReached,
)
from core_service.subscription_limits.subscription_limit_enforcement import (
    PlanLimitKind,
    PlanUsage,
    SubscriptionLimitEnforcement,
)
from core_service.subscription_limits.subscription_plan import NO_PLAN_LIMIT, SubscriptionPlanLimit

class CountingCounter:
    def __init__(self, employees: int = 0) -> None:
        self.employees = employees
        self.locked: list[PlanLimitKind] = []

    def lock_plan_usage(self, kind: PlanLimitKind) -> None:
        self.locked.append(kind)

    def count_active_employee_accounts(self) -> int:
        return self.employees


def _enforcement(counter: CountingCounter) -> SubscriptionLimitEnforcement:
    return SubscriptionLimitEnforcement(counter)


def test_the_eleventh_employee_is_refused_on_a_ten_employee_plan() -> None:
    with pytest.raises(ActiveEmployeeAccountLimitReached) as refused:
        _enforcement(CountingCounter(employees=10)).ensure_tenant_within_plan_limit(
            SubscriptionPlanLimit(10, None), PlanLimitKind.ACTIVE_EMPLOYEE_ACCOUNTS)
    assert refused.value.details == {"maximum": 10}


def test_the_tenth_employee_is_accepted() -> None:
    usage = _enforcement(CountingCounter(employees=9)).ensure_tenant_within_plan_limit(
        SubscriptionPlanLimit(10, None), PlanLimitKind.ACTIVE_EMPLOYEE_ACCOUNTS)
    assert usage == PlanUsage(count_before=9, maximum=10)


def test_unlimited_neither_locks_nor_counts() -> None:
    counter = CountingCounter(employees=10_000)
    enforcement = _enforcement(counter)
    assert enforcement.ensure_tenant_within_plan_limit(NO_PLAN_LIMIT, PlanLimitKind.ACTIVE_EMPLOYEE_ACCOUNTS) is None
    assert counter.locked == []


@pytest.mark.requires_tenant_database
def test_the_counter_counts_active_employees_only(tenant_database_session) -> None:
    from sqlalchemy import text

    from core_service.authentication.account_type import AccountType
    from core_service.subscription_limits.subscription_limit_enforcement import SqlAlchemyPlanUsageCounter
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account

    counter = SqlAlchemyPlanUsageCounter(tenant_database_session)
    employees_before = counter.count_active_employee_accounts()
    add_test_account(tenant_database_session, AccountType.TENANT_EMPLOYEE)
    add_test_account(tenant_database_session, AccountType.TENANT_ADMIN)
    add_test_account(tenant_database_session, AccountType.CUSTOMER)
    inactive = add_test_account(tenant_database_session, AccountType.TENANT_EMPLOYEE)
    tenant_database_session.execute(text("UPDATE user_accounts SET is_active = false WHERE user_account_id = :id"),
                                    {"id": inactive.user_account_id})
    assert counter.count_active_employee_accounts() == employees_before + 1
