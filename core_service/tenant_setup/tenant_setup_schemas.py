"""Request and response shapes (DTOs) of tenant setup: priority levels (ADR-016), departments (FR-05),
complaint types (D17), the AI analysis settings (FR-36) and the organization's profile (FR-08).

The urgency rank is never sent by the client: it follows from `minimum_urgency_score`
(see `priority_level.ranked_by_urgency`). Responses include it so the frontend
does not compute it again. Length limits come from the record modules, so the
DTOs, the tables and the published OpenAPI schema all use the same values.

Sprint 2 (platform administration and tenant setup): the priority levels are read only (the default set, for a
complaint type's level); defining and revising them, and the AI analysis settings, return with Sprint 4.
"""

from collections.abc import Iterable
from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, PlainSerializer, StringConstraints

from core_service.tenant_setup.complaint_type import (
    MAXIMUM_COMPLAINT_TYPE_NAME_LENGTH,
    ComplaintType,
    ComplaintTypeChanges,
)
from core_service.tenant_setup.department import (
    MAXIMUM_DEPARTMENT_DESCRIPTION_LENGTH,
    MAXIMUM_DEPARTMENT_NAME_LENGTH,
    Department,
    DepartmentChanges,
)
from core_service.tenant_setup.priority_level import (
    PriorityLevel,
    order_for_display,
    ranked_by_urgency,
)
from core_service.tenant_setup.public_tenant_branding import PublicTenantBranding
from core_service.tenant_setup.tenant_profile import (
    MAXIMUM_CONTACT_EMAIL_LENGTH,
    MAXIMUM_CONTACT_PHONE_NUMBER_LENGTH,
    MAXIMUM_ORGANIZATION_NAME_LENGTH,
    MAXIMUM_POSTAL_ADDRESS_LENGTH,
    MAXIMUM_WORKING_HOURS_LENGTH,
    StoredTenantProfile,
    TenantProfile,
)

UrgencyScoreOutput = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]
DepartmentName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAXIMUM_DEPARTMENT_NAME_LENGTH)
]
DepartmentDescription = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=MAXIMUM_DEPARTMENT_DESCRIPTION_LENGTH)
]


class _PartialRevisionRequest(BaseModel):
    """Only the fields sent are changed; a field sent as null is ignored."""

    model_config = ConfigDict(extra="forbid")

    def sent_changes(self) -> dict[str, object]:
        return self.model_dump(exclude_unset=True, exclude_none=True)


"""FR-34: the days from submission to the default due date of a complaint at this level."""


class PriorityLevelResponse(BaseModel):
    priority_level_id: UUID
    name_ar: str
    name_en: str
    urgency_rank: int | None = Field(description="1 is the most urgent active level; null when inactive.")
    minimum_urgency_score: UrgencyScoreOutput
    trigger_keywords: list[str]
    is_fallback_when_assessment_fails: bool
    is_active: bool
    due_within_days: int | None


def ranked_priority_level_responses(priority_levels: Iterable[PriorityLevel]) -> list[PriorityLevelResponse]:
    """Levels in display order, each active level with its urgency rank."""
    priority_levels = list(priority_levels)
    ranks = {level.priority_level_id: rank for rank, level in ranked_by_urgency(priority_levels)}
    return [
        PriorityLevelResponse(
            priority_level_id=level.priority_level_id,
            name_ar=level.name_ar,
            name_en=level.name_en,
            urgency_rank=ranks.get(level.priority_level_id),
            minimum_urgency_score=level.minimum_urgency_score,
            trigger_keywords=list(level.trigger_keywords),
            is_fallback_when_assessment_fails=level.is_fallback_when_assessment_fails,
            is_active=level.is_active,
            due_within_days=level.due_within_days,
        )
        for level in order_for_display(priority_levels)
    ]


class DepartmentDefinitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name_ar: DepartmentName
    name_en: DepartmentName
    description: DepartmentDescription = ""


class DepartmentRevisionRequest(_PartialRevisionRequest):
    name_ar: DepartmentName | None = None
    name_en: DepartmentName | None = None
    description: DepartmentDescription | None = None
    is_active: bool | None = None

    def sent_changes(self) -> DepartmentChanges:
        return DepartmentChanges(**super().sent_changes())


ComplaintTypeName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAXIMUM_COMPLAINT_TYPE_NAME_LENGTH)
]


class ComplaintTypeDefinitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    department_id: UUID
    name_ar: ComplaintTypeName
    name_en: ComplaintTypeName
    priority_level_id: UUID


class ComplaintTypeRevisionRequest(_PartialRevisionRequest):
    department_id: UUID | None = None
    name_ar: ComplaintTypeName | None = None
    name_en: ComplaintTypeName | None = None
    priority_level_id: UUID | None = None
    is_active: bool | None = None

    def sent_changes(self) -> ComplaintTypeChanges:
        return ComplaintTypeChanges(**super().sent_changes())


class ComplaintTypeResponse(BaseModel):
    complaint_type_id: UUID
    department_id: UUID
    name_ar: str
    name_en: str
    priority_level_id: UUID
    is_active: bool
    # The customer groups the types by department, and a customer cannot list the departments.
    department_name_ar: str
    department_name_en: str

    @classmethod
    def from_complaint_type(cls, complaint_type: ComplaintType, department: Department) -> "ComplaintTypeResponse":
        return cls(
            complaint_type_id=complaint_type.complaint_type_id,
            department_id=complaint_type.department_id,
            name_ar=complaint_type.name_ar,
            name_en=complaint_type.name_en,
            priority_level_id=complaint_type.priority_level_id,
            is_active=complaint_type.is_active,
            department_name_ar=department.name_ar,
            department_name_en=department.name_en,
        )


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


# --- The organization's profile (FR-08) ---

CONTACT_EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
CONTACT_PHONE_NUMBER_PATTERN = r"^\+?[0-9][0-9 ()\-]{3,29}$"


def _empty_text_as_none(value: object) -> object:
    return None if isinstance(value, str) and not value.strip() else value


OrganizationName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAXIMUM_ORGANIZATION_NAME_LENGTH)
]


def _optional_text(maximum_length: int, pattern: str | None = None):
    """Optional: an empty or blank value is stored as no value."""
    return Annotated[
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=maximum_length, pattern=pattern)] | None,
        BeforeValidator(_empty_text_as_none),
    ]


class TenantProfileRevisionRequest(BaseModel):
    """The whole form: the tenant admin sends every field, and an empty optional field clears it."""

    model_config = ConfigDict(extra="forbid")

    organization_name_ar: OrganizationName
    organization_name_en: OrganizationName
    contact_email: _optional_text(MAXIMUM_CONTACT_EMAIL_LENGTH, CONTACT_EMAIL_PATTERN) = None
    contact_phone_number: _optional_text(MAXIMUM_CONTACT_PHONE_NUMBER_LENGTH, CONTACT_PHONE_NUMBER_PATTERN) = None
    postal_address: _optional_text(MAXIMUM_POSTAL_ADDRESS_LENGTH) = None
    working_hours: _optional_text(MAXIMUM_WORKING_HOURS_LENGTH) = None
    # An IANA name; left out, the saved time zone stays (step 7b).
    time_zone: str | None = None

    def to_profile(self) -> TenantProfile:
        values = self.model_dump()
        if values["time_zone"] is None:
            del values["time_zone"]
        return TenantProfile(**values)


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


class TenantBrandColorRequest(BaseModel):
    brand_color: str | None = Field(pattern=r"^#[0-9A-Fa-f]{6}$")  # None: back to the platform's colour


class TenantBrandingResponse(BaseModel):
    """The organization's look after a change (FR-04); the same values as in `PublicTenantBrandingResponse`."""

    brand_color: str | None
    logo_url: str | None


class TenantProfileResponse(BaseModel):
    organization_name_ar: str | None
    organization_name_en: str | None
    contact_email: str | None
    contact_phone_number: str | None
    postal_address: str | None
    working_hours: str | None
    time_zone: str
    revised_at: datetime | None

    @classmethod
    def from_stored_profile(cls, stored: StoredTenantProfile) -> "TenantProfileResponse":
        profile = stored.profile
        return cls(
            organization_name_ar=profile.organization_name_ar,
            organization_name_en=profile.organization_name_en,
            contact_email=profile.contact_email,
            contact_phone_number=profile.contact_phone_number,
            postal_address=profile.postal_address,
            working_hours=profile.working_hours,
            time_zone=profile.time_zone,
            revised_at=stored.revised_at,
        )
