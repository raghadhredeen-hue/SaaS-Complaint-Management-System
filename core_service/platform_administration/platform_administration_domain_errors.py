from core_service.domain_rule_violation import DomainRuleViolation
from core_service.tenant_resolver.tenant_directory_entry import TenantAccessStatus


class PlatformAlreadySetUp(DomainRuleViolation):
    """The setup page creates the first super admin only; once one exists it refuses (FR-01)."""

    def __init__(self) -> None:
        super().__init__("The platform already has a super admin.")


class TenantAccountNotFound(DomainRuleViolation):
    def __init__(self, tenant_id) -> None:
        super().__init__("No such organization.", {"tenant_id": str(tenant_id)})


class TenantAccessStatusChangeNotAllowed(DomainRuleViolation):
    """Only approving a pending tenant, suspending an active one and reactivating a suspended one are allowed."""

    def __init__(self, current: TenantAccessStatus, requested: TenantAccessStatus) -> None:
        super().__init__(
            "This status change is not allowed.", {"current_status": current.value, "requested_status": requested.value}
        )


class TenantProvisioningUnavailable(DomainRuleViolation):
    """Creating a tenant's database needs POSTGRESQL_ADMIN_URL, which this server was started without."""

    def __init__(self) -> None:
        super().__init__("New organizations cannot be created on this server at the moment.")


class SubscriptionPlanNotFound(DomainRuleViolation):
    def __init__(self, subscription_plan_id) -> None:
        super().__init__("No such subscription plan.", {"subscription_plan_id": str(subscription_plan_id)})


class SubscriptionPlanNameTaken(DomainRuleViolation):
    """Each name of a plan is unique in its language, without case or surrounding spaces (FR-02)."""

    def __init__(self) -> None:
        super().__init__("Another subscription plan has this name.")


class SubscriptionPlanLimitInvalid(DomainRuleViolation):
    """A limit is a whole number from 1 to 1,000,000, or none at all ("no limit")."""

    def __init__(self) -> None:
        super().__init__("A plan limit is a whole number from 1 to 1,000,000, or no limit.")


class DefaultSubscriptionPlanCannotBeDeleted(DomainRuleViolation):
    """New tenants get the default plan, so it always exists; another plan must be made default first."""

    def __init__(self) -> None:
        super().__init__("The default subscription plan cannot be deleted.")


class SubscriptionPlanInUse(DomainRuleViolation):
    """A plan is deleted only once its tenants were moved to another plan (FR-02)."""

    def __init__(self, tenant_count: int) -> None:
        super().__init__("Organizations are still on this subscription plan.", {"tenant_count": tenant_count})


class ActiveEmployeeAccountLimitReached(DomainRuleViolation):
    """The tenant already has as many active employees as its plan allows (D11)."""

    def __init__(self, maximum: int) -> None:
        super().__init__("The organization's plan allows no more active employees.", {"maximum": maximum})


class TenantMonthlyComplaintLimitReached(DomainRuleViolation):
    """The tenant received as many complaints this month as its plan allows (D11, R3)."""

    def __init__(self, maximum: int) -> None:
        super().__init__("The organization receives no more complaints this month.", {"maximum": maximum})


class RejectionReasonInvalid(DomainRuleViolation):
    """A registration is rejected with a reason of 1 to 500 characters; it is emailed to the tenant admin (step 7b)."""

    def __init__(self) -> None:
        super().__init__("A rejection needs a reason of 1 to 500 characters.")
