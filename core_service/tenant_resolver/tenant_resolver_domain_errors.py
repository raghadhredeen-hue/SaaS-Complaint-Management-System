from core_service.domain_rule_violation import DomainRuleViolation
from core_service.tenant_resolver.tenant_directory_entry import TenantAccessStatus


class TenantNotIdentified(DomainRuleViolation):
    """The request carries neither an access token nor a tenant subdomain (or `X-Tenant-Slug`)."""

    def __init__(self) -> None:
        super().__init__("The request does not say which organization it is for.")


class TenantNotFound(DomainRuleViolation):
    def __init__(self) -> None:
        super().__init__("No organization with this address.")


class TenantMismatch(DomainRuleViolation):
    """The access token belongs to another tenant than the subdomain the request was sent to."""

    def __init__(self) -> None:
        super().__init__("The access token belongs to another organization.")


class TenantAccessRefused(DomainRuleViolation):
    def __init__(self, access_status: TenantAccessStatus) -> None:
        super().__init__("This organization cannot be used at the moment.", {"access_status": access_status.value})


class TenantSlugInvalid(DomainRuleViolation):
    """A tenant's address is 3 to 40 lowercase letters, digits or hyphens, starting with a letter (FR-01)."""

    def __init__(self, message: str = "A tenant address is 3 to 40 lowercase letters, digits or hyphens.") -> None:
        super().__init__(message)


class TenantSlugTaken(DomainRuleViolation):
    """Another tenant already has this address (it names its subdomain and its database)."""

    def __init__(self) -> None:
        super().__init__("Another organization already has this address.")
