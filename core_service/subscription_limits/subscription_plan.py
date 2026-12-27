"""A subscription plan as the directory database knows it (FR-02, D11), independent of any database driver.

Every tenant is on exactly one plan; a new tenant gets the plan marked default. A limit of None means
"no limit". The limits are enforced by `ensure_tenant_within_plan_limit()` (D11), which reads them from
the tenant the Tenant Resolver accepted, so a new limit applies from the tenant's next request.
"""

from dataclasses import dataclass
from uuid import UUID

MAXIMUM_SUBSCRIPTION_PLAN_NAME_LENGTH = 80
MAXIMUM_PLAN_LIMIT_VALUE = 1_000_000


@dataclass(frozen=True, slots=True)
class SubscriptionPlanLimit:
    max_active_employee_accounts: int | None
    max_complaints_per_month: int | None


NO_PLAN_LIMIT = SubscriptionPlanLimit(None, None)


@dataclass(frozen=True, slots=True)
class SubscriptionPlan:
    subscription_plan_id: UUID
    name_ar: str
    name_en: str
    limit: SubscriptionPlanLimit
    is_default: bool = False


@dataclass(frozen=True, slots=True)
class SubscriptionPlanWithTenantCount:
    plan: SubscriptionPlan
    tenant_count: int
