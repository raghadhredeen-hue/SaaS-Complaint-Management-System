"""The organization's profile (FR-08): the information the tenant admin fills in about the organization they manage.

Its name in Arabic and English, how to contact it, and one operational
preference: its working hours. The tenant admin never submits complaints; the
profile form is the tenant admin's own event source, as the complaint form is
the customer's: saving it dispatches `TenantProfileRevised`.

Its time zone (step 7b, an IANA name) sets where its plan month starts and the
zone its pages show times in; it is chosen when the organization is created.

The name in the directory database (`tenants.display_name`) is the name the
platform registered the tenant under (FR-01). The names here are the ones the
organization shows to its own users.
"""

from dataclasses import dataclass, fields
from datetime import datetime
from uuid import UUID

MAXIMUM_ORGANIZATION_NAME_LENGTH = 120
MAXIMUM_CONTACT_EMAIL_LENGTH = 320
MAXIMUM_CONTACT_PHONE_NUMBER_LENGTH = 30
MAXIMUM_POSTAL_ADDRESS_LENGTH = 300
MAXIMUM_WORKING_HOURS_LENGTH = 200
DEFAULT_TENANT_TIME_ZONE = "Asia/Damascus"


@dataclass(frozen=True, slots=True)
class TenantProfile:
    """Every field is empty until the tenant admin fills in the form; a new tenant starts with its registered name."""

    organization_name_ar: str | None = None
    organization_name_en: str | None = None
    contact_email: str | None = None
    contact_phone_number: str | None = None
    postal_address: str | None = None
    working_hours: str | None = None
    time_zone: str = DEFAULT_TENANT_TIME_ZONE

    def values_that_differ_from(self, other: "TenantProfile") -> dict[str, str | None]:
        """The fields whose value is not `other`'s, with this profile's value."""
        return {
            field.name: getattr(self, field.name)
            for field in fields(self)
            if getattr(self, field.name) != getattr(other, field.name)
        }


@dataclass(frozen=True, slots=True)
class StoredTenantProfile:
    profile: TenantProfile
    revised_at: datetime | None             # None until the tenant admin first saves the form
    revised_by_account_id: UUID | None
