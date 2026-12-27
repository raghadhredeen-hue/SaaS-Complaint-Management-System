"""What a tenant shows on its own address before anyone logs in: its names, its logo and its colour (FR-04, FR-08).

The login page of `{tenant_slug}.{platform domain}` shows the organization the
user is logging in to, and the interface header shows the same name after login.
Each name is the profile's name in that language, else the profile's other
name, else the name the platform registered the tenant under: there is always
one. The logo address and the main colour stay empty until the tenant admin sets
them (`tenant_branding.py`); the platform's icon and colours are shown until then.

Only what any visitor of the address may see belongs here.
"""

from dataclasses import dataclass

from core_service.tenant_setup.tenant_branding import TenantBranding
from core_service.tenant_setup.tenant_profile import TenantProfile


@dataclass(frozen=True, slots=True)
class PublicTenantBranding:
    organization_name_ar: str
    organization_name_en: str
    logo_url: str | None
    time_zone: str = "Asia/Damascus"  # the zone its pages show times in (step 7b)
    brand_color: str | None = None  # FR-04: `#RRGGBB`, or None for the platform's

    def organization_name_in(self, language: str) -> str:
        """The name a reader of this language sees (the welcome email of a new customer, FR-38)."""
        return self.organization_name_ar if language == "ar" else self.organization_name_en


def public_tenant_branding_of(
    profile: TenantProfile,
    registered_name: str,
    branding: TenantBranding = TenantBranding(),
    logo_url: str | None = None,
) -> PublicTenantBranding:
    """`logo_url`: the public address of `branding.logo`, built by the caller from its route (none without a logo)."""
    return PublicTenantBranding(
        organization_name_ar=profile.organization_name_ar or profile.organization_name_en or registered_name,
        organization_name_en=profile.organization_name_en or profile.organization_name_ar or registered_name,
        logo_url=logo_url if branding.logo else None,
        time_zone=profile.time_zone,
        brand_color=branding.brand_color,
    )
