"""Domain events of tenant setup. They never leave Core Service."""

from dataclasses import dataclass
from uuid import UUID

from core_service.tenant_setup.tenant_profile import TenantProfile


@dataclass(frozen=True, slots=True)
class TenantProfileRevised:
    """The tenant admin saved the organization's profile form with at least one changed value (FR-08)."""

    previous_profile: TenantProfile
    revised_profile: TenantProfile
    revised_by_account_id: UUID

    def changed_values(self) -> dict[str, str | None]:
        return self.revised_profile.values_that_differ_from(self.previous_profile)


@dataclass(frozen=True, slots=True)
class TenantBrandingRevised:
    """The tenant admin changed the organization's main colour or logo (FR-04).

    `changed_values`: `brand_color` (the new colour, or None for the platform's) and/or `logo_id` (the new
    logo, or None when removed). `replaced_logo_id`: the logo no longer used, whose file is deleted after the commit.
    """

    revised_by_account_id: UUID
    changed_values: dict[str, str | None]
    replaced_logo_id: UUID | None = None
