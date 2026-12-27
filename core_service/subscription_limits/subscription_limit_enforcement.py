"""`ensure_tenant_within_plan_limit()`: the one place where a subscription plan's limits are enforced (D11, R3).

Called where accounts and complaints are added (`EmployeeAccountManagement.create_employee_account`,
`ComplaintSubmission.submit_complaint`), in the adding transaction:
1. a transaction lock per tenant and per kind of limit, so two additions at the limit cannot both pass;
2. the count of the real rows: the active employees (the tenant admin is not one), or the complaints
   submitted since the month started at local midnight in the tenant's time zone (step 7b);
3. at the limit, `ActiveEmployeeAccountLimitReached` / `TenantMonthlyComplaintLimitReached` (409).
A limit of None ("no limit") neither locks nor counts. The complaint that brings the count to the limit
raises `MonthlyComplaintLimitReached`, once a month (`monthly_complaint_limit_notices`).
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from enum import StrEnum
from typing import Protocol

from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from core_service.complaint_lifecycle.complaint_domain_events import MonthlyComplaintLimitReached
from core_service.platform_administration.platform_administration_domain_errors import (
    ActiveEmployeeAccountLimitReached,
    TenantMonthlyComplaintLimitReached,
)
from core_service.repositories.subscription_limits.plan_usage_tables import MonthlyComplaintLimitNoticeRow
from core_service.subscription_limits.subscription_plan import SubscriptionPlanLimit
from core_service.tenant_setup.tenant_time_zone import month_start_in_utc


class PlanLimitKind(StrEnum):
    ACTIVE_EMPLOYEE_ACCOUNTS = "active_employee_accounts"
    MONTHLY_COMPLAINTS = "monthly_complaints"


@dataclass(frozen=True, slots=True)
class PlanUsage:
    count_before: int  # before the row being added
    maximum: int
    month_starts_on: date | None  # the complaints' month; None for employees


class PlanUsageCounter(Protocol):
    def lock_plan_usage(self, kind: PlanLimitKind) -> None: ...

    def count_active_employee_accounts(self) -> int: ...

    def count_complaints_submitted_since(self, start: datetime) -> int: ...

    def record_monthly_complaint_limit_notice(self, month_starts_on: date) -> bool:
        """True when this month had no notice yet (and now has one)."""
        ...


class SqlAlchemyPlanUsageCounter:
    def __init__(self, tenant_database_session: Session) -> None:
        self._session = tenant_database_session

    def lock_plan_usage(self, kind: PlanLimitKind) -> None:
        # Released at the end of the transaction; one tenant database per tenant, so the key is per tenant.
        self._session.execute(text("SELECT pg_advisory_xact_lock(hashtext(:key))"), {"key": f"plan_usage:{kind.value}"})

    def count_active_employee_accounts(self) -> int:
        from core_service.authentication.account_type import AccountType
        from core_service.repositories.authentication.user_account_tables import UserAccountRow

        return self._session.scalar(
            select(func.count()).select_from(UserAccountRow).where(
                UserAccountRow.account_type == AccountType.TENANT_EMPLOYEE, UserAccountRow.is_active.is_(True)
            )
        )

    def count_complaints_submitted_since(self, start: datetime) -> int:
        from core_service.repositories.complaint_lifecycle.complaint_tables import ComplaintRow

        return self._session.scalar(select(func.count()).select_from(ComplaintRow).where(ComplaintRow.submitted_at >= start))

    def record_monthly_complaint_limit_notice(self, month_starts_on: date) -> bool:
        inserted = self._session.execute(
            insert(MonthlyComplaintLimitNoticeRow).values(month_starts_on=month_starts_on)
            .on_conflict_do_nothing(index_elements=["month_starts_on"])
            .returning(MonthlyComplaintLimitNoticeRow.month_starts_on)
        ).first()
        return inserted is not None


def _utc_now() -> datetime:
    return datetime.now(UTC)


class SubscriptionLimitEnforcement:
    def __init__(
        self,
        plan_usage_counter: PlanUsageCounter,
        time_zone_of_tenant: Callable[[], str],
        current_time: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._counter = plan_usage_counter
        self._time_zone_of_tenant = time_zone_of_tenant
        self._current_time = current_time

    def ensure_tenant_within_plan_limit(self, limit: SubscriptionPlanLimit, kind: PlanLimitKind) -> PlanUsage | None:
        """None when the plan has no limit of this kind; otherwise the usage before the row being added."""
        if kind is PlanLimitKind.ACTIVE_EMPLOYEE_ACCOUNTS:
            maximum = limit.max_active_employee_accounts
            if maximum is None:
                return None
            self._counter.lock_plan_usage(kind)
            count = self._counter.count_active_employee_accounts()
            if count >= maximum:
                raise ActiveEmployeeAccountLimitReached(maximum)
            return PlanUsage(count, maximum, None)

        maximum = limit.max_complaints_per_month
        if maximum is None:
            return None
        self._counter.lock_plan_usage(kind)
        month_starts_on, start = month_start_in_utc(self._time_zone_of_tenant(), self._current_time())
        count = self._counter.count_complaints_submitted_since(start)
        if count >= maximum:
            raise TenantMonthlyComplaintLimitReached(maximum)
        return PlanUsage(count, maximum, month_starts_on)

    def note_complaint_accepted(self, usage: PlanUsage | None) -> MonthlyComplaintLimitReached | None:
        """The event when this complaint brought the month to its limit and nobody was told yet this month."""
        if usage is None or usage.month_starts_on is None or usage.count_before + 1 < usage.maximum:
            return None
        if not self._counter.record_monthly_complaint_limit_notice(usage.month_starts_on):
            return None
        return MonthlyComplaintLimitReached(usage.month_starts_on, usage.maximum)


def subscription_limit_enforcement_for(tenant_database_session: Session) -> SubscriptionLimitEnforcement:
    """The plan limits of one tenant database (D11), its month in the tenant's own time zone (step 7b)."""
    from core_service.repositories.tenant_setup.tenant_profile_repository import SqlAlchemyTenantProfileRepository

    return SubscriptionLimitEnforcement(
        SqlAlchemyPlanUsageCounter(tenant_database_session),
        lambda: SqlAlchemyTenantProfileRepository(tenant_database_session).get_tenant_profile().profile.time_zone,
    )
