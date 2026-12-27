"""Subscription plans (FR-02): the super admin defines, revises, makes default and deletes them.

Names are unique in each language without case or surrounding spaces; one plan is always the default
and is never deleted; a plan tenants are on is refused deletion with their count. Every change is one
entry of the platform log; a refused change is none.
"""

from uuid import uuid4

import pytest

from core_service.platform_administration.platform_administration_domain_errors import (
    DefaultSubscriptionPlanCannotBeDeleted,
    SubscriptionPlanInUse,
    SubscriptionPlanLimitInvalid,
    SubscriptionPlanNameTaken,
    SubscriptionPlanNotFound,
)
from core_service.platform_administration.platform_audit_log_entry import PlatformAction
from core_service.platform_administration.subscription_plan_management import SubscriptionPlanManagement
from core_service.subscription_limits.subscription_plan import NO_PLAN_LIMIT, SubscriptionPlanLimit
from core_service.tests.in_memory_repositories.in_memory_platform_repositories import (
    InMemoryPlatformAuditLog,
    InMemorySubscriptionPlans,
)

OWNER_ID = uuid4()


@pytest.fixture
def plans() -> InMemorySubscriptionPlans:
    return InMemorySubscriptionPlans()  # "الأساسية" / "Basic", 10 / 500, the default


@pytest.fixture
def log() -> InMemoryPlatformAuditLog:
    return InMemoryPlatformAuditLog()


@pytest.fixture
def management(plans, log) -> SubscriptionPlanManagement:
    return SubscriptionPlanManagement(plans, log)


def test_a_plan_name_that_differs_only_in_spaces_or_case_is_taken(management) -> None:
    management.define_plan("المتقدمة", "Advanced", SubscriptionPlanLimit(50, 3000), OWNER_ID)
    with pytest.raises(SubscriptionPlanNameTaken):
        management.define_plan("خطة", " advanced ", NO_PLAN_LIMIT, OWNER_ID)
    with pytest.raises(SubscriptionPlanNameTaken):
        management.define_plan(" الأساسية ", "Other", NO_PLAN_LIMIT, OWNER_ID)


def test_renaming_a_plan_to_its_own_name_is_not_taken(management, plans) -> None:
    basic = plans.default_plan()
    revised = management.revise_plan(basic.subscription_plan_id, {"name_en": " BASIC "}, OWNER_ID)
    assert revised.name_en == "BASIC"


def test_making_a_plan_default_unmarks_the_previous_default(management, plans) -> None:
    advanced = management.define_plan("المتقدمة", "Advanced", SubscriptionPlanLimit(50, 3000), OWNER_ID)
    management.make_default(advanced.subscription_plan_id, OWNER_ID)
    assert [entry.plan.name_en for entry in management.list_plans() if entry.plan.is_default] == ["Advanced"]
    assert management.list_plans()[0].plan.name_en == "Advanced"  # the default first


def test_the_default_plan_cannot_be_deleted(management, plans) -> None:
    with pytest.raises(DefaultSubscriptionPlanCannotBeDeleted):
        management.delete_plan(plans.default_plan().subscription_plan_id, OWNER_ID)


def test_a_plan_with_tenants_cannot_be_deleted_and_says_how_many(management, plans) -> None:
    advanced = management.define_plan("المتقدمة", "Advanced", SubscriptionPlanLimit(50, 3000), OWNER_ID)
    plans.tenant_counts[advanced.subscription_plan_id] = 1
    with pytest.raises(SubscriptionPlanInUse) as refused:
        management.delete_plan(advanced.subscription_plan_id, OWNER_ID)
    assert refused.value.details == {"tenant_count": 1}


def test_a_plan_without_tenants_is_deleted(management, plans) -> None:
    advanced = management.define_plan("المتقدمة", "Advanced", SubscriptionPlanLimit(50, 3000), OWNER_ID)
    management.delete_plan(advanced.subscription_plan_id, OWNER_ID)
    assert plans.find_plan(advanced.subscription_plan_id) is None


@pytest.mark.parametrize("limit", [SubscriptionPlanLimit(0, None), SubscriptionPlanLimit(None, 1_000_001)])
def test_a_limit_outside_1_to_1000000_is_refused(management, limit) -> None:
    with pytest.raises(SubscriptionPlanLimitInvalid):
        management.define_plan("خطة", "Plan", limit, OWNER_ID)


def test_unlimited_is_kept_as_none(management, plans) -> None:
    basic = plans.default_plan()
    revised = management.revise_plan(basic.subscription_plan_id, {"max_complaints_per_month": None}, OWNER_ID)
    assert revised.limit == SubscriptionPlanLimit(10, None)


def test_a_missing_plan_is_not_found(management) -> None:
    with pytest.raises(SubscriptionPlanNotFound):
        management.revise_plan(uuid4(), {"name_en": "X"}, OWNER_ID)


def test_every_plan_change_is_one_platform_log_entry_and_a_refused_one_none(management, plans, log) -> None:
    advanced = management.define_plan("المتقدمة", "Advanced", SubscriptionPlanLimit(50, 3000), OWNER_ID)
    management.revise_plan(advanced.subscription_plan_id, {"max_active_employee_accounts": 60}, OWNER_ID)
    management.make_default(advanced.subscription_plan_id, OWNER_ID)
    with pytest.raises(DefaultSubscriptionPlanCannotBeDeleted):
        management.delete_plan(advanced.subscription_plan_id, OWNER_ID)
    management.delete_plan(plans.find_plan_named("Basic").subscription_plan_id, OWNER_ID)
    assert log.actions() == [
        PlatformAction.SUBSCRIPTION_PLAN_DEFINED, PlatformAction.SUBSCRIPTION_PLAN_REVISED,
        PlatformAction.SUBSCRIPTION_PLAN_MADE_DEFAULT, PlatformAction.SUBSCRIPTION_PLAN_DELETED,
    ]
    assert log.entries[1].action_details == {
        "name_ar": "المتقدمة", "name_en": "Advanced",
        "changes": {"max_active_employee_accounts": {"before": 50, "after": 60}},
    }
    assert all(entry.performed_by_super_admin_account_id == OWNER_ID for entry in log.entries)
