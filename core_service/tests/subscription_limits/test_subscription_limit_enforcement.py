"""Plan limits are enforced where accounts and complaints are added (D11, R3; step 7b, approach (a)).

The count is taken from the real rows, under a per-tenant lock, in the adding transaction: the employee
past the limit and the complaint past the monthly limit are refused, "no limit" neither locks nor counts,
and the complaint that reaches the limit raises the once-a-month event.
"""

import threading
import time
from datetime import UTC, date, datetime, timedelta

import pytest

from core_service.platform_administration.platform_administration_domain_errors import (
    ActiveEmployeeAccountLimitReached,
    TenantMonthlyComplaintLimitReached,
)
from core_service.subscription_limits.subscription_limit_enforcement import (
    PlanLimitKind,
    PlanUsage,
    SubscriptionLimitEnforcement,
)
from core_service.subscription_limits.subscription_plan import NO_PLAN_LIMIT, SubscriptionPlanLimit

NOW = datetime(2026, 11, 24, 10, 0, tzinfo=UTC)


class CountingCounter:
    def __init__(self, employees: int = 0, complaints: int = 0) -> None:
        self.employees, self.complaints = employees, complaints
        self.locked: list[PlanLimitKind] = []
        self.counted_since: list[datetime] = []
        self.notices: set[date] = set()

    def lock_plan_usage(self, kind: PlanLimitKind) -> None:
        self.locked.append(kind)

    def count_active_employee_accounts(self) -> int:
        return self.employees

    def count_complaints_submitted_since(self, start: datetime) -> int:
        self.counted_since.append(start)
        return self.complaints

    def record_monthly_complaint_limit_notice(self, month_starts_on: date) -> bool:
        if month_starts_on in self.notices:
            return False
        self.notices.add(month_starts_on)
        return True


def _enforcement(counter: CountingCounter, time_zone: str = "Asia/Damascus") -> SubscriptionLimitEnforcement:
    return SubscriptionLimitEnforcement(counter, lambda: time_zone, current_time=lambda: NOW)


def test_the_eleventh_employee_is_refused_on_a_ten_employee_plan() -> None:
    with pytest.raises(ActiveEmployeeAccountLimitReached) as refused:
        _enforcement(CountingCounter(employees=10)).ensure_tenant_within_plan_limit(
            SubscriptionPlanLimit(10, None), PlanLimitKind.ACTIVE_EMPLOYEE_ACCOUNTS)
    assert refused.value.details == {"maximum": 10}


def test_the_tenth_employee_is_accepted() -> None:
    usage = _enforcement(CountingCounter(employees=9)).ensure_tenant_within_plan_limit(
        SubscriptionPlanLimit(10, None), PlanLimitKind.ACTIVE_EMPLOYEE_ACCOUNTS)
    assert usage == PlanUsage(count_before=9, maximum=10, month_starts_on=None)


def test_complaint_500_is_accepted_and_501_refused_on_a_500_plan() -> None:
    usage = _enforcement(CountingCounter(complaints=499)).ensure_tenant_within_plan_limit(
        SubscriptionPlanLimit(None, 500), PlanLimitKind.MONTHLY_COMPLAINTS)
    assert usage == PlanUsage(count_before=499, maximum=500, month_starts_on=date(2026, 11, 1))
    with pytest.raises(TenantMonthlyComplaintLimitReached) as refused:
        _enforcement(CountingCounter(complaints=500)).ensure_tenant_within_plan_limit(
            SubscriptionPlanLimit(None, 500), PlanLimitKind.MONTHLY_COMPLAINTS)
    assert refused.value.details == {"maximum": 500}


def test_the_month_is_counted_from_local_midnight_of_the_tenant() -> None:
    counter = CountingCounter()
    _enforcement(counter, "Asia/Damascus").ensure_tenant_within_plan_limit(
        SubscriptionPlanLimit(None, 5), PlanLimitKind.MONTHLY_COMPLAINTS)
    assert counter.counted_since == [datetime(2026, 10, 31, 21, 0, tzinfo=UTC)]
    assert counter.locked == [PlanLimitKind.MONTHLY_COMPLAINTS]


def test_unlimited_neither_locks_nor_counts() -> None:
    counter = CountingCounter(employees=10_000, complaints=10_000)
    enforcement = _enforcement(counter)
    assert enforcement.ensure_tenant_within_plan_limit(NO_PLAN_LIMIT, PlanLimitKind.ACTIVE_EMPLOYEE_ACCOUNTS) is None
    assert enforcement.ensure_tenant_within_plan_limit(NO_PLAN_LIMIT, PlanLimitKind.MONTHLY_COMPLAINTS) is None
    assert counter.locked == [] and counter.counted_since == []


def test_the_complaint_that_reaches_the_limit_raises_the_event_once_a_month() -> None:
    counter = CountingCounter()
    enforcement = _enforcement(counter)
    below = enforcement.note_complaint_accepted(PlanUsage(498, 500, date(2026, 11, 1)))
    reached = enforcement.note_complaint_accepted(PlanUsage(499, 500, date(2026, 11, 1)))
    raised_again = enforcement.note_complaint_accepted(PlanUsage(599, 600, date(2026, 11, 1)))  # limit raised mid-month
    next_month = enforcement.note_complaint_accepted(PlanUsage(499, 500, date(2026, 12, 1)))
    assert below is None and raised_again is None
    assert (reached.month_starts_on, reached.maximum) == (date(2026, 11, 1), 500)
    assert next_month.month_starts_on == date(2026, 12, 1)
    assert enforcement.note_complaint_accepted(None) is None


@pytest.mark.requires_tenant_database
def test_the_counter_counts_active_employees_only_and_complaints_since_the_start(tenant_database_session) -> None:
    from sqlalchemy import text

    from core_service.authentication.account_type import AccountType
    from core_service.subscription_limits.subscription_limit_enforcement import SqlAlchemyPlanUsageCounter
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account, add_test_complaint

    counter = SqlAlchemyPlanUsageCounter(tenant_database_session)
    employees_before = counter.count_active_employee_accounts()
    add_test_account(tenant_database_session, AccountType.TENANT_EMPLOYEE)
    add_test_account(tenant_database_session, AccountType.TENANT_ADMIN)
    add_test_account(tenant_database_session, AccountType.CUSTOMER)
    inactive = add_test_account(tenant_database_session, AccountType.TENANT_EMPLOYEE)
    tenant_database_session.execute(text("UPDATE user_accounts SET is_active = false WHERE user_account_id = :id"),
                                    {"id": inactive.user_account_id})
    assert counter.count_active_employee_accounts() == employees_before + 1

    start = datetime.now(UTC) - timedelta(minutes=1)
    complaints_before = counter.count_complaints_submitted_since(start)
    old_complaint, _ = add_test_complaint(tenant_database_session)
    tenant_database_session.execute(text("UPDATE complaints SET submitted_at = :old WHERE complaint_id = :id"),
                                    {"old": start - timedelta(days=40), "id": old_complaint})
    add_test_complaint(tenant_database_session)
    assert counter.count_complaints_submitted_since(start) == complaints_before + 1
    assert counter.record_monthly_complaint_limit_notice(date(2026, 11, 1)) is True
    assert counter.record_monthly_complaint_limit_notice(date(2026, 11, 1)) is False


@pytest.mark.requires_tenant_database
def test_two_simultaneous_complaints_at_limit_minus_one_accept_one(postgresql_test_cluster) -> None:
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    from core_service.subscription_limits.subscription_limit_enforcement import SqlAlchemyPlanUsageCounter
    from core_service.tests.database_fixtures.isolated_tenant_databases import provision_test_tenants
    from core_service.tests.database_fixtures.tenant_test_data import add_test_complaint

    tenant = provision_test_tenants(postgresql_test_cluster, 1)[0]
    engine = create_engine(postgresql_test_cluster.database_url(tenant.database_name))
    limit = SubscriptionPlanLimit(None, 2)
    with Session(engine) as session, session.begin():
        add_test_complaint(session)  # 1 of 2 this month

    first_holds_the_lock = threading.Event()
    outcomes: list[str] = []

    def submit(hold_the_lock: bool) -> None:
        with Session(engine) as session, session.begin():
            enforcement = SubscriptionLimitEnforcement(SqlAlchemyPlanUsageCounter(session), lambda: "Asia/Damascus")
            try:
                enforcement.ensure_tenant_within_plan_limit(limit, PlanLimitKind.MONTHLY_COMPLAINTS)
            except TenantMonthlyComplaintLimitReached as refused:
                outcomes.append(refused.__class__.__name__)
                return
            add_test_complaint(session)
            if hold_the_lock:
                first_holds_the_lock.set()
                time.sleep(0.5)  # the second request is waiting for the lock meanwhile
            outcomes.append("accepted")

    first = threading.Thread(target=submit, args=(True,))
    first.start()
    first_holds_the_lock.wait(timeout=10)
    second = threading.Thread(target=submit, args=(False,))
    second.start()
    first.join()
    second.join()
    engine.dispose()
    assert sorted(outcomes) == ["TenantMonthlyComplaintLimitReached", "accepted"]
