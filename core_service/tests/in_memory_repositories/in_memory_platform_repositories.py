"""In-memory super admins, tenant directory, provisioning and tenant units of work, for the platform use-case tests (FR-01)."""

from contextlib import contextmanager
from dataclasses import dataclass, replace
from uuid import UUID, uuid4

from datetime import UTC, datetime

from core_service.authentication.super_admin_account import SuperAdminAccount, SuperAdminCredentials
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.platform_administration.platform_audit_log_entry import (
    PlatformAction,
    PlatformAuditLogEntry,
    PlatformAuditLogPage,
)
from core_service.subscription_limits.subscription_plan import (
    SubscriptionPlan,
    SubscriptionPlanLimit,
    SubscriptionPlanWithTenantCount,
)
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_directory_entry import TenantAccessStatus, TenantDirectoryEntry
from core_service.tenant_setup.tenant_database_provisioning import tenant_database_name_for
from core_service.tests.in_memory_repositories.in_memory_user_account_and_delegation_repositories import (
    InMemoryUserAccountRepository,
)


class InMemorySuperAdminAccountRepository:
    def __init__(self) -> None:
        self.accounts: dict[UUID, tuple[SuperAdminAccount, str]] = {}
        self.setup_lock_count = 0

    def find_super_admin_account(self, super_admin_account_id: UUID) -> SuperAdminAccount | None:
        found = self.accounts.get(super_admin_account_id)
        return found[0] if found else None

    def find_super_admin_credentials_by_email(self, email: str) -> SuperAdminCredentials | None:
        wanted = email.strip().lower()
        return next(
            (SuperAdminCredentials(account, password_hash) for account, password_hash in self.accounts.values()
             if account.email.lower() == wanted),
            None,
        )

    def count_super_admin_accounts(self) -> int:
        return len(self.accounts)

    def lock_super_admin_accounts_for_setup(self) -> int:
        self.setup_lock_count += 1
        return len(self.accounts)

    def add_super_admin_account(self, account: SuperAdminAccount, password_hash: str) -> None:
        self.accounts[account.super_admin_account_id] = (account, password_hash)


class InMemoryPlatformAuditLog:
    def __init__(self) -> None:
        self.entries: list[PlatformAuditLogEntry] = []

    def record(self, platform_action, performed_by_super_admin_account_id, *, tenant_id=None, subscription_plan_id=None,
               action_details=None) -> None:
        self.entries.append(PlatformAuditLogEntry(
            uuid4(), PlatformAction(platform_action), performed_by_super_admin_account_id, datetime.now(UTC), None,
            tenant_id, subscription_plan_id, dict(action_details or {}),
        ))

    def actions(self) -> list[PlatformAction]:
        return [entry.platform_action for entry in self.entries]

    def list_entries(self, platform_action, page: int, page_size: int) -> PlatformAuditLogPage:
        found = [entry for entry in reversed(self.entries) if platform_action in (None, entry.platform_action)]
        return PlatformAuditLogPage(found[(page - 1) * page_size: page * page_size], len(found), page, page_size)


class InMemorySubscriptionPlans:
    """Starts as migration 0003 does: "الأساسية" / "Basic" (10, 500), the default."""

    def __init__(self) -> None:
        basic = SubscriptionPlan(uuid4(), "الأساسية", "Basic", SubscriptionPlanLimit(10, 500), True)
        self.plans: dict[UUID, SubscriptionPlan] = {basic.subscription_plan_id: basic}
        self.tenant_counts: dict[UUID, int] = {}

    def default_plan(self) -> SubscriptionPlan:
        return next(plan for plan in self.plans.values() if plan.is_default)

    def list_plans_with_tenant_counts(self) -> list[SubscriptionPlanWithTenantCount]:
        return [SubscriptionPlanWithTenantCount(plan, self.tenant_counts.get(plan_id, 0)) for plan_id, plan in self.plans.items()]

    def find_plan(self, subscription_plan_id):
        return self.plans.get(subscription_plan_id)

    def find_plan_named(self, name: str):
        wanted = name.strip().casefold()
        return next((plan for plan in self.plans.values() if wanted in (plan.name_ar.casefold(), plan.name_en.casefold())), None)

    def add_plan(self, plan: SubscriptionPlan) -> None:
        self.plans[plan.subscription_plan_id] = replace(plan, is_default=False)

    def lock_plan(self, subscription_plan_id):
        return self.plans.get(subscription_plan_id)

    def save_plan(self, plan: SubscriptionPlan) -> None:
        self.plans[plan.subscription_plan_id] = replace(plan, is_default=self.plans[plan.subscription_plan_id].is_default)

    def make_default(self, subscription_plan_id) -> None:
        self.plans = {plan_id: replace(plan, is_default=plan_id == subscription_plan_id) for plan_id, plan in self.plans.items()}

    def count_tenants_on_plan(self, subscription_plan_id) -> int:
        return self.tenant_counts.get(subscription_plan_id, 0)

    def delete_plan(self, subscription_plan_id) -> None:
        del self.plans[subscription_plan_id]


class InMemoryTenantDirectory:
    def __init__(self, entries: list[TenantDirectoryEntry] | None = None, plans: "InMemorySubscriptionPlans | None" = None) -> None:
        self.entries = {entry.tenant_id: entry for entry in entries or []}
        self.plans = plans
        self.locked_tenant_ids: list[UUID] = []

    def find_tenant_by_slug(self, tenant_slug: str) -> TenantDirectoryEntry | None:
        return next((entry for entry in self.entries.values() if entry.tenant_slug == tenant_slug), None)

    def find_tenant_by_id(self, tenant_id: UUID) -> TenantDirectoryEntry | None:
        return self.entries.get(tenant_id)

    def list_tenants(self) -> list[TenantDirectoryEntry]:
        return sorted(self.entries.values(), key=lambda entry: entry.tenant_slug)

    def register_tenant(self, entry: TenantDirectoryEntry) -> None:
        if entry.subscription_plan_id is None and self.plans is not None:
            default = self.plans.default_plan()
            entry = replace(entry, subscription_plan_id=default.subscription_plan_id, subscription_plan_limit=default.limit)
        self.entries[entry.tenant_id] = entry
        return entry

    def lock_tenant(self, tenant_id: UUID) -> TenantDirectoryEntry | None:
        self.locked_tenant_ids.append(tenant_id)
        return self.entries.get(tenant_id)

    def save_tenant_name_and_access_status(self, tenant_id, display_name, access_status) -> TenantDirectoryEntry:
        self.entries[tenant_id] = replace(self.entries[tenant_id], display_name=display_name, access_status=access_status)
        return self.entries[tenant_id]

    def save_tenant_subscription_plan(self, tenant_id, subscription_plan_id) -> TenantDirectoryEntry:
        limit = self.plans.find_plan(subscription_plan_id).limit if self.plans else self.entries[tenant_id].subscription_plan_limit
        self.entries[tenant_id] = replace(
            self.entries[tenant_id], subscription_plan_id=subscription_plan_id, subscription_plan_limit=limit
        )
        return self.entries[tenant_id]

    def delete_tenant(self, tenant_id) -> None:
        del self.entries[tenant_id]


@dataclass
class InMemoryTenantUnitOfWork:
    """What `TenantUnitOfWork` gives: a session (here, the tenant's in-memory accounts) and its dispatcher."""

    session: InMemoryUserAccountRepository
    domain_event_dispatcher: DomainEventDispatcher


class InMemoryTenants:
    """Each tenant's accounts and the events dispatched in its units of work; and a provisioner over them."""

    def __init__(self) -> None:
        self.accounts_by_slug: dict[str, InMemoryUserAccountRepository] = {}
        self.events_by_slug: dict[str, list[object]] = {}
        self.provisioned: list[dict] = []
        self.fail_while_adding_first_accounts = False
        self.dropped_database_names: list[str] = []

    def accounts_of(self, tenant_slug: str) -> InMemoryUserAccountRepository:
        return self.accounts_by_slug.setdefault(tenant_slug, InMemoryUserAccountRepository())

    @contextmanager
    def unit_of_work(self, tenant: ResolvedTenant):
        events = self.events_by_slug.setdefault(tenant.tenant_slug, [])
        subscriptions = DomainEventSubscriptions()
        for event_type in _PLATFORM_EVENT_TYPES:
            subscriptions.subscribe_in_transaction(event_type, events.append)
        yield InMemoryTenantUnitOfWork(self.accounts_of(tenant.tenant_slug), DomainEventDispatcher(subscriptions))

    def provision_tenant(self, tenant_slug, display_name, tenant_directory_writer, *, access_status, registration_source,
                         add_first_accounts=None, time_zone="Asia/Damascus", initial_logo=None) -> TenantDirectoryEntry:
        database_name = tenant_database_name_for(tenant_slug)
        entry = TenantDirectoryEntry(uuid4(), tenant_slug, display_name, database_name, access_status, registration_source)
        tenant = ResolvedTenant(entry.tenant_id, tenant_slug, database_name, display_name)
        self.provisioned.append({"tenant_slug": tenant_slug, "access_status": access_status, "source": registration_source,
                                 "time_zone": time_zone, "initial_logo": initial_logo})
        try:
            if add_first_accounts is not None:
                with self.unit_of_work(tenant) as unit:
                    if self.fail_while_adding_first_accounts:
                        raise RuntimeError("the tenant database went away")
                    add_first_accounts(unit, tenant)
        except BaseException:
            self.dropped_database_names.append(database_name)
            raise
        return tenant_directory_writer.register_tenant(entry)


def _platform_event_types():
    from core_service.platform_administration.platform_administration_domain_events import (
        TenantAdminAccountInvited,
        TenantRegistrationApproved,
    )

    return (TenantAdminAccountInvited, TenantRegistrationApproved)


_PLATFORM_EVENT_TYPES = _platform_event_types()


def entry(slug: str, status: TenantAccessStatus, name: str | None = None) -> TenantDirectoryEntry:
    return TenantDirectoryEntry(uuid4(), slug, name or slug, tenant_database_name_for(slug), status)
