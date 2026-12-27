"""The only reader and writer of `subscription_plans` in the directory database (FR-02, ADR-002).

`SubscriptionPlanReader` serves the lists; `SubscriptionPlanWriter` the super admin's changes (ISP).
Deleting locks the plan first, so a tenant cannot be moved onto it between the count and the delete;
the foreign key of `tenants` (RESTRICT) refuses it anyway.
"""

from typing import Protocol
from uuid import UUID

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from core_service.repositories.directory_db.directory_database_tables import SubscriptionPlanRow, TenantRow
from core_service.subscription_limits.subscription_plan import (
    SubscriptionPlan,
    SubscriptionPlanLimit,
    SubscriptionPlanWithTenantCount,
)


class SubscriptionPlanReader(Protocol):
    def list_plans_with_tenant_counts(self) -> list[SubscriptionPlanWithTenantCount]: ...

    def find_plan(self, subscription_plan_id: UUID) -> SubscriptionPlan | None: ...

    def find_plan_named(self, name: str) -> SubscriptionPlan | None:
        """The plan whose Arabic or English name is `name`, without case or surrounding spaces."""
        ...


class SubscriptionPlanWriter(Protocol):
    def add_plan(self, plan: SubscriptionPlan) -> None: ...

    def lock_plan(self, subscription_plan_id: UUID) -> SubscriptionPlan | None: ...

    def save_plan(self, plan: SubscriptionPlan) -> None: ...

    def make_default(self, subscription_plan_id: UUID) -> None: ...

    def count_tenants_on_plan(self, subscription_plan_id: UUID) -> int: ...

    def delete_plan(self, subscription_plan_id: UUID) -> None: ...


class SqlAlchemySubscriptionPlanRepository:
    def __init__(self, directory_database_session: Session) -> None:
        self._session = directory_database_session

    def list_plans_with_tenant_counts(self) -> list[SubscriptionPlanWithTenantCount]:
        tenant_count = (
            select(func.count()).select_from(TenantRow)
            .where(TenantRow.subscription_plan_id == SubscriptionPlanRow.subscription_plan_id)
            .scalar_subquery()
        )
        rows = self._session.execute(select(SubscriptionPlanRow, tenant_count)).all()
        return [SubscriptionPlanWithTenantCount(_plan_from_row(row), count) for row, count in rows]

    def find_plan(self, subscription_plan_id: UUID) -> SubscriptionPlan | None:
        row = self._session.get(SubscriptionPlanRow, subscription_plan_id)
        return _plan_from_row(row) if row else None

    def find_plan_named(self, name: str) -> SubscriptionPlan | None:
        wanted = name.strip().lower()
        row = self._session.scalars(
            select(SubscriptionPlanRow).where(
                or_(func.lower(SubscriptionPlanRow.name_ar) == wanted, func.lower(SubscriptionPlanRow.name_en) == wanted)
            ).limit(1)
        ).first()
        return _plan_from_row(row) if row else None

    def add_plan(self, plan: SubscriptionPlan) -> None:
        self._session.add(
            SubscriptionPlanRow(
                subscription_plan_id=plan.subscription_plan_id, name_ar=plan.name_ar, name_en=plan.name_en,
                max_active_employee_accounts=plan.limit.max_active_employee_accounts,
                max_complaints_per_month=plan.limit.max_complaints_per_month, is_default=False,
            )
        )
        self._session.flush()

    def lock_plan(self, subscription_plan_id: UUID) -> SubscriptionPlan | None:
        row = self._session.get(SubscriptionPlanRow, subscription_plan_id, with_for_update=True)
        return _plan_from_row(row) if row else None

    def save_plan(self, plan: SubscriptionPlan) -> None:
        row = self._session.get(SubscriptionPlanRow, plan.subscription_plan_id)
        row.name_ar, row.name_en = plan.name_ar, plan.name_en
        row.max_active_employee_accounts = plan.limit.max_active_employee_accounts
        row.max_complaints_per_month = plan.limit.max_complaints_per_month
        self._session.flush()

    def make_default(self, subscription_plan_id: UUID) -> None:
        # Unmark first: the partial unique index allows one default at any moment.
        self._session.execute(update(SubscriptionPlanRow).where(SubscriptionPlanRow.is_default).values(is_default=False))
        self._session.execute(
            update(SubscriptionPlanRow)
            .where(SubscriptionPlanRow.subscription_plan_id == subscription_plan_id)
            .values(is_default=True)
        )
        self._session.expire_all()

    def count_tenants_on_plan(self, subscription_plan_id: UUID) -> int:
        return self._session.scalar(
            select(func.count()).select_from(TenantRow).where(TenantRow.subscription_plan_id == subscription_plan_id)
        )

    def delete_plan(self, subscription_plan_id: UUID) -> None:
        self._session.delete(self._session.get(SubscriptionPlanRow, subscription_plan_id))
        self._session.flush()


def _plan_from_row(row: SubscriptionPlanRow) -> SubscriptionPlan:
    return SubscriptionPlan(
        row.subscription_plan_id, row.name_ar, row.name_en,
        SubscriptionPlanLimit(row.max_active_employee_accounts, row.max_complaints_per_month), row.is_default,
    )
