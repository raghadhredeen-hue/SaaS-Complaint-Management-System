"""`ensure_tenant_within_plan_limit()`: the one place where a subscription plan's limits are enforced (D11, R3).

Called where employee accounts are added or reactivated (`EmployeeAccountManagement.create_employee_account`,
`EmployeeAccountActivation`), in the adding transaction:
1. a transaction lock per tenant and per kind of limit, so two additions at the limit cannot both pass;
2. the count of the real rows: the active employees (the tenant admin is not one);
3. at the limit, `ActiveEmployeeAccountLimitReached` (409).
A limit of None ("no limit") neither locks nor counts.

Sprint 1 (account management): the active employees limit only. The monthly complaints limit, its count in the
tenant's time zone and its once-a-month notice return with complaint submission (Sprint 3).
"""

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from core_service.platform_administration.platform_administration_domain_errors import (
    ActiveEmployeeAccountLimitReached,
)
from core_service.subscription_limits.subscription_plan import SubscriptionPlanLimit


class PlanLimitKind(StrEnum):
    ACTIVE_EMPLOYEE_ACCOUNTS = "active_employee_accounts"


@dataclass(frozen=True, slots=True)
class PlanUsage:
    count_before: int  # before the row being added
    maximum: int


class PlanUsageCounter(Protocol):
    def lock_plan_usage(self, kind: PlanLimitKind) -> None: ...

    def count_active_employee_accounts(self) -> int: ...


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


class SubscriptionLimitEnforcement:
    def __init__(self, plan_usage_counter: PlanUsageCounter) -> None:
        self._counter = plan_usage_counter

    def ensure_tenant_within_plan_limit(self, limit: SubscriptionPlanLimit, kind: PlanLimitKind) -> PlanUsage | None:
        """None when the plan has no limit of this kind; otherwise the usage before the row being added."""
        maximum = limit.max_active_employee_accounts
        if maximum is None:
            return None
        self._counter.lock_plan_usage(kind)
        count = self._counter.count_active_employee_accounts()
        if count >= maximum:
            raise ActiveEmployeeAccountLimitReached(maximum)
        return PlanUsage(count, maximum)


def subscription_limit_enforcement_for(tenant_database_session: Session) -> SubscriptionLimitEnforcement:
    """The plan limits of one tenant database (D11)."""
    return SubscriptionLimitEnforcement(SqlAlchemyPlanUsageCounter(tenant_database_session))
