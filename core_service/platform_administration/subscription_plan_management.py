"""`SubscriptionPlanManagement`: the super admin's subscription plans (FR-02, D11).

The default plan first, then by English name.

Sprint 1 (account management): listing the plans only, for choosing an organization's plan (FR-01). Defining,
revising, deleting a plan and changing the default plan return with the plans page (FR-02, Sprint 2).
"""

from collections.abc import Callable
from uuid import UUID, uuid4

from core_service.platform_administration.platform_audit_log import PlatformAuditLogRecorder
from core_service.repositories.directory_db.subscription_plan_repository import (
    SubscriptionPlanReader,
    SubscriptionPlanWriter,
)
from core_service.subscription_limits.subscription_plan import (
    SubscriptionPlanWithTenantCount,
)


class SubscriptionPlanRepository(SubscriptionPlanReader, SubscriptionPlanWriter):
    pass


class SubscriptionPlanManagement:
    def __init__(
        self,
        subscription_plans: SubscriptionPlanRepository,
        platform_audit_log_recorder: PlatformAuditLogRecorder,
        new_plan_id: Callable[[], UUID] = uuid4,
    ) -> None:
        self._plans = subscription_plans
        self._log = platform_audit_log_recorder
        self._new_plan_id = new_plan_id

    def list_plans(self) -> list[SubscriptionPlanWithTenantCount]:
        """The default plan first, then by English name."""
        return sorted(
            self._plans.list_plans_with_tenant_counts(),
            key=lambda entry: (not entry.plan.is_default, entry.plan.name_en.casefold()),
        )
