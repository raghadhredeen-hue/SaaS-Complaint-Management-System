"""`SubscriptionPlanManagement`: the super admin's subscription plans (FR-02, D11).

- Each plan has an Arabic and an English name, unique in its language without case or surrounding
  spaces, and two limits: the most active employees and the most complaints a month (None: no limit;
  otherwise 1 to 1,000,000).
- Exactly one plan is the default: new tenants get it. Making another plan default unmarks the old one,
  and the default plan is never deleted.
- A plan tenants are on is refused deletion, with their count, until they are moved to another plan.
- Every change records one platform log entry in the same transaction (step 7b); a refused change none.
"""

from collections.abc import Callable
from typing import TypedDict
from uuid import UUID, uuid4

from core_service.platform_administration.platform_administration_domain_errors import (
    DefaultSubscriptionPlanCannotBeDeleted,
    SubscriptionPlanInUse,
    SubscriptionPlanLimitInvalid,
    SubscriptionPlanNameTaken,
    SubscriptionPlanNotFound,
)
from core_service.platform_administration.platform_audit_log import PlatformAuditLogRecorder
from core_service.platform_administration.platform_audit_log_entry import PlatformAction
from core_service.repositories.directory_db.subscription_plan_repository import (
    SubscriptionPlanReader,
    SubscriptionPlanWriter,
)
from core_service.subscription_limits.subscription_plan import (
    MAXIMUM_PLAN_LIMIT_VALUE,
    SubscriptionPlan,
    SubscriptionPlanLimit,
    SubscriptionPlanWithTenantCount,
)


class SubscriptionPlanChanges(TypedDict, total=False):
    name_ar: str
    name_en: str
    max_active_employee_accounts: int | None
    max_complaints_per_month: int | None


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

    def define_plan(
        self, name_ar: str, name_en: str, limit: SubscriptionPlanLimit, performed_by_super_admin_account_id: UUID
    ) -> SubscriptionPlan:
        plan = SubscriptionPlan(self._new_plan_id(), _cleaned(name_ar), _cleaned(name_en), _checked(limit))
        self._ensure_names_are_free(plan)
        self._plans.add_plan(plan)
        self._log.record(
            PlatformAction.SUBSCRIPTION_PLAN_DEFINED, performed_by_super_admin_account_id,
            subscription_plan_id=plan.subscription_plan_id, action_details=_details_of(plan),
        )
        return plan

    def revise_plan(
        self, subscription_plan_id: UUID, changes: SubscriptionPlanChanges, performed_by_super_admin_account_id: UUID
    ) -> SubscriptionPlan:
        current = self._locked(subscription_plan_id)
        limit = current.limit
        revised = SubscriptionPlan(
            current.subscription_plan_id,
            _cleaned(changes.get("name_ar", current.name_ar)),
            _cleaned(changes.get("name_en", current.name_en)),
            _checked(SubscriptionPlanLimit(
                changes.get("max_active_employee_accounts", limit.max_active_employee_accounts),
                changes.get("max_complaints_per_month", limit.max_complaints_per_month),
            )),
            current.is_default,
        )
        if revised == current:
            return current
        self._ensure_names_are_free(revised)
        self._plans.save_plan(revised)
        before, after = _details_of(current), _details_of(revised)
        self._log.record(
            PlatformAction.SUBSCRIPTION_PLAN_REVISED, performed_by_super_admin_account_id,
            subscription_plan_id=subscription_plan_id,
            action_details={
                "name_ar": revised.name_ar, "name_en": revised.name_en,
                "changes": {key: {"before": before[key], "after": after[key]} for key in after if before[key] != after[key]},
            },
        )
        return revised

    def make_default(self, subscription_plan_id: UUID, performed_by_super_admin_account_id: UUID) -> SubscriptionPlan:
        plan = self._locked(subscription_plan_id)
        if plan.is_default:
            return plan
        self._plans.make_default(subscription_plan_id)
        self._log.record(
            PlatformAction.SUBSCRIPTION_PLAN_MADE_DEFAULT, performed_by_super_admin_account_id,
            subscription_plan_id=subscription_plan_id, action_details={"name_ar": plan.name_ar, "name_en": plan.name_en},
        )
        return SubscriptionPlan(plan.subscription_plan_id, plan.name_ar, plan.name_en, plan.limit, True)

    def delete_plan(self, subscription_plan_id: UUID, performed_by_super_admin_account_id: UUID) -> None:
        plan = self._locked(subscription_plan_id)
        if plan.is_default:
            raise DefaultSubscriptionPlanCannotBeDeleted()
        tenant_count = self._plans.count_tenants_on_plan(subscription_plan_id)
        if tenant_count:
            raise SubscriptionPlanInUse(tenant_count)
        self._plans.delete_plan(subscription_plan_id)
        self._log.record(
            PlatformAction.SUBSCRIPTION_PLAN_DELETED, performed_by_super_admin_account_id,
            subscription_plan_id=subscription_plan_id, action_details=_details_of(plan),
        )

    def _locked(self, subscription_plan_id: UUID) -> SubscriptionPlan:
        plan = self._plans.lock_plan(subscription_plan_id)
        if plan is None:
            raise SubscriptionPlanNotFound(subscription_plan_id)
        return plan

    def _ensure_names_are_free(self, plan: SubscriptionPlan) -> None:
        for name in (plan.name_ar, plan.name_en):
            holder = self._plans.find_plan_named(name)
            if holder is not None and holder.subscription_plan_id != plan.subscription_plan_id:
                raise SubscriptionPlanNameTaken()


def _cleaned(name: str) -> str:
    return " ".join(name.split())


def _checked(limit: SubscriptionPlanLimit) -> SubscriptionPlanLimit:
    for value in (limit.max_active_employee_accounts, limit.max_complaints_per_month):
        if value is not None and not 1 <= value <= MAXIMUM_PLAN_LIMIT_VALUE:
            raise SubscriptionPlanLimitInvalid()
    return limit


def _details_of(plan: SubscriptionPlan) -> dict[str, object]:
    return {
        "name_ar": plan.name_ar, "name_en": plan.name_en,
        "max_active_employee_accounts": plan.limit.max_active_employee_accounts,
        "max_complaints_per_month": plan.limit.max_complaints_per_month,
    }
