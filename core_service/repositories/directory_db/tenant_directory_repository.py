"""The only reader and writer of `tenants` in the directory database (ADR-002).

`TenantDirectoryReader` is what the Tenant Resolver and the migration runner
depend on; `TenantDirectoryWriter` is used by provisioning only, and
`TenantAccountWriter` by the super admin's tenant management (FR-01) (ISP).

Every entry read carries the limits of its tenant's subscription plan (FR-02, D11): the Tenant
Resolver reads the tenant and its plan in one query, so a new limit applies from the next request.
A tenant registered without a plan gets the default one here, the only place that decides it, for
the super admin's tenants, the self-registered ones and the demo seed alike.
"""

from typing import Protocol
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from core_service.repositories.directory_db.directory_database_tables import SubscriptionPlanRow, TenantRow
from core_service.subscription_limits.subscription_plan import SubscriptionPlanLimit
from core_service.tenant_resolver.tenant_directory_entry import TenantAccessStatus, TenantDirectoryEntry


class TenantDirectoryReader(Protocol):
    def find_tenant_by_slug(self, tenant_slug: str) -> TenantDirectoryEntry | None: ...

    def find_tenant_by_id(self, tenant_id: UUID) -> TenantDirectoryEntry | None: ...

    def list_tenants(self) -> list[TenantDirectoryEntry]: ...


class TenantDirectoryWriter(Protocol):
    def register_tenant(self, entry: TenantDirectoryEntry) -> TenantDirectoryEntry:
        """Returns the entry as registered, with its subscription plan."""
        ...


class TenantAccountWriter(Protocol):
    def lock_tenant(self, tenant_id: UUID) -> TenantDirectoryEntry | None:
        """The tenant, locked against another change until the end of the transaction. None when it does not exist."""
        ...

    def save_tenant_name_and_access_status(
        self, tenant_id: UUID, display_name: str, access_status: TenantAccessStatus
    ) -> TenantDirectoryEntry: ...

    def save_tenant_subscription_plan(self, tenant_id: UUID, subscription_plan_id: UUID) -> TenantDirectoryEntry: ...

    def delete_tenant(self, tenant_id: UUID) -> None: ...


class SqlAlchemyTenantDirectoryRepository:
    def __init__(self, directory_database_session: Session) -> None:
        self._session = directory_database_session

    def find_tenant_by_slug(self, tenant_slug: str) -> TenantDirectoryEntry | None:
        return self._find_tenant_with_plan(TenantRow.tenant_slug == tenant_slug)

    def find_tenant_by_id(self, tenant_id: UUID) -> TenantDirectoryEntry | None:
        return self._find_tenant_with_plan(TenantRow.tenant_id == tenant_id)

    def list_tenants(self) -> list[TenantDirectoryEntry]:
        rows = self._session.execute(
            select(TenantRow, SubscriptionPlanRow).join(SubscriptionPlanRow).order_by(TenantRow.tenant_slug)
        ).all()
        return [_entry_from_row(tenant, plan) for tenant, plan in rows]

    def register_tenant(self, entry: TenantDirectoryEntry) -> TenantDirectoryEntry:
        row = TenantRow(
            tenant_id=entry.tenant_id,
            tenant_slug=entry.tenant_slug,
            display_name=entry.display_name,
            database_name=entry.database_name,
            access_status=entry.access_status,
            registration_source=entry.registration_source,
            subscription_plan_id=entry.subscription_plan_id or self._default_subscription_plan_id(),
        )
        self._session.add(row)
        self._session.flush()
        self._session.refresh(row)
        return self._entry_of(row)

    def lock_tenant(self, tenant_id: UUID) -> TenantDirectoryEntry | None:
        row = self._session.get(TenantRow, tenant_id, with_for_update=True)
        return self._entry_of(row) if row else None

    def save_tenant_name_and_access_status(
        self, tenant_id: UUID, display_name: str, access_status: TenantAccessStatus
    ) -> TenantDirectoryEntry:
        row = self._session.get(TenantRow, tenant_id)
        row.display_name = display_name
        row.access_status = access_status
        self._session.flush()
        return self._entry_of(row)

    def save_tenant_subscription_plan(self, tenant_id: UUID, subscription_plan_id: UUID) -> TenantDirectoryEntry:
        row = self._session.get(TenantRow, tenant_id)
        row.subscription_plan_id = subscription_plan_id
        self._session.flush()
        return self._entry_of(row)

    def delete_tenant(self, tenant_id: UUID) -> None:
        self._session.delete(self._session.get(TenantRow, tenant_id))
        self._session.flush()

    def _find_tenant_with_plan(self, condition) -> TenantDirectoryEntry | None:
        found = self._session.execute(select(TenantRow, SubscriptionPlanRow).join(SubscriptionPlanRow).where(condition)).first()
        return _entry_from_row(*found) if found else None

    def _entry_of(self, row: TenantRow) -> TenantDirectoryEntry:
        return _entry_from_row(row, self._session.get(SubscriptionPlanRow, row.subscription_plan_id))

    def _default_subscription_plan_id(self) -> UUID:
        plan_id = self._session.scalars(
            select(SubscriptionPlanRow.subscription_plan_id).where(SubscriptionPlanRow.is_default)
        ).one_or_none()
        if plan_id is None:
            raise LookupError("No default subscription plan; directory migration 0003 creates one.")
        return plan_id


def _entry_from_row(row: TenantRow, plan: SubscriptionPlanRow) -> TenantDirectoryEntry:
    return TenantDirectoryEntry(
        row.tenant_id, row.tenant_slug, row.display_name, row.database_name, row.access_status,
        row.registration_source, row.created_at, row.subscription_plan_id,
        SubscriptionPlanLimit(plan.max_active_employee_accounts, plan.max_complaints_per_month),
    )
