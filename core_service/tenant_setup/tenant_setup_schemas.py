"""Request and response shapes (DTOs) of tenant setup.

Sprint 1 (account management): the department list that the employee form chooses from (FR-06) and the public
branding of the organization's login pages. The shapes of priority levels (ADR-016), editing departments (FR-05),
complaint types (D17), the AI analysis settings (FR-36), the organization's profile (FR-08) and its branding
(FR-04) return with the sprints that use them.
"""

from uuid import UUID

from pydantic import BaseModel

from core_service.tenant_setup.department import Department
from core_service.tenant_setup.public_tenant_branding import PublicTenantBranding


class DepartmentResponse(BaseModel):
    department_id: UUID
    name_ar: str
    name_en: str
    description: str
    is_active: bool

    @classmethod
    def from_department(cls, department: Department) -> "DepartmentResponse":
        return cls(
            department_id=department.department_id,
            name_ar=department.name_ar,
            name_en=department.name_en,
            description=department.description,
            is_active=department.is_active,
        )


class PublicTenantBrandingResponse(BaseModel):
    """Read without a login, on the tenant's address (`public_tenant_branding.py`)."""

    organization_name_ar: str
    organization_name_en: str
    logo_url: str | None
    time_zone: str  # the zone the organization's pages show times in (step 7b)
    brand_color: str | None  # FR-04: `#RRGGBB`, or None for the platform's colours

    @classmethod
    def from_branding(cls, branding: PublicTenantBranding) -> "PublicTenantBrandingResponse":
        return cls(
            organization_name_ar=branding.organization_name_ar,
            organization_name_en=branding.organization_name_en,
            logo_url=branding.logo_url,
            time_zone=branding.time_zone,
            brand_color=branding.brand_color,
        )
