"""Request and response bodies of platform administration (FR-01, FR-02, FR-03): the platform setup, the super
admin's tenant management, the public tenant registration, subscription plans, the platform log and the dashboard."""

import base64
import binascii
from datetime import datetime
from typing import Annotated
from uuid import UUID

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from core_service.subscription_limits.subscription_plan import (
    MAXIMUM_PLAN_LIMIT_VALUE,
    MAXIMUM_SUBSCRIPTION_PLAN_NAME_LENGTH,
    SubscriptionPlanLimit,
    SubscriptionPlanWithTenantCount,
)

from core_service.authentication.authentication_schemas import DisplayName, NewPassword, TypedEmail
from core_service.authentication.super_admin_login import PlatformLoginResult
from core_service.authentication.user_accounts.user_account import InterfaceLanguage
from core_service.platform_administration.tenant_account_management import (
    FirstTenantAdmin,
    TenantAccountChanges,
    TenantCreationForm,
    TenantInitialLogo,
    TenantRegistrationForm,
)
from core_service.repositories.directory_db.directory_database_tables import (
    MAXIMUM_TENANT_DISPLAY_NAME_LENGTH,
    MAXIMUM_TENANT_SLUG_LENGTH,
)
from core_service.repositories.platform_administration.platform_dashboard_query import PlatformDashboard
from core_service.tenant_resolver.tenant_directory_entry import (
    TenantAccessStatus,
    TenantDirectoryEntry,
    TenantRegistrationSource,
)
from core_service.tenant_setup.tenant_profile import DEFAULT_TENANT_TIME_ZONE

TenantName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAXIMUM_TENANT_DISPLAY_NAME_LENGTH)
]
# The pattern itself is checked by the use case (`tenant_slug_invalid`), so the page can say what is wrong.
TenantSlugInput = Annotated[
    str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=1, max_length=MAXIMUM_TENANT_SLUG_LENGTH)
]


class PlatformSetupStatusResponse(BaseModel):
    is_open: bool


class PlatformSetupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: DisplayName
    email: TypedEmail
    password: NewPassword


class PlatformLoginResponse(BaseModel):
    access_token: str
    display_name: str
    email: str

    @classmethod
    def from_login_result(cls, result: PlatformLoginResult) -> "PlatformLoginResponse":
        account = result.super_admin_account
        return cls(access_token=result.access_token, display_name=account.display_name, email=account.email)


class TenantAccountResponse(BaseModel):
    tenant_id: UUID
    tenant_slug: str
    display_name: str
    access_status: TenantAccessStatus
    registration_source: TenantRegistrationSource
    registered_at: datetime | None
    subscription_plan_id: UUID | None

    @classmethod
    def from_entry(cls, entry: TenantDirectoryEntry) -> "TenantAccountResponse":
        return cls(
            tenant_id=entry.tenant_id,
            tenant_slug=entry.tenant_slug,
            display_name=entry.display_name,
            access_status=entry.access_status,
            registration_source=entry.registration_source,
            registered_at=entry.registered_at,
            subscription_plan_id=entry.subscription_plan_id,
        )


class TenantCreationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: TenantName
    tenant_slug: TenantSlugInput
    tenant_admin_display_name: DisplayName
    tenant_admin_email: TypedEmail
    tenant_admin_preferred_language: InterfaceLanguage
    # An IANA name; checked by the use case (`tenant_time_zone_unknown`). Left out: Damascus (step 7b).
    time_zone: str = DEFAULT_TENANT_TIME_ZONE
    initial_logo_file_name: str | None = None
    initial_logo_content_base64: str | None = None

    @field_validator("initial_logo_content_base64")
    @classmethod
    def _logo_content_is_base64(cls, value: str | None) -> str | None:
        """Checked with the rest of the request, so a malformed logo is a 422 (`request_invalid`), not a 500."""
        if value is not None:
            try:
                base64.b64decode(value, validate=True)
            except (binascii.Error, ValueError) as error:
                raise ValueError("initial_logo_content_base64 is not valid base64") from error
        return value

    def form(self) -> TenantCreationForm:
        initial_logo = None
        if self.initial_logo_file_name and self.initial_logo_content_base64:
            content = base64.b64decode(self.initial_logo_content_base64, validate=True)  # checked by the validator
            initial_logo = TenantInitialLogo(content, self.initial_logo_file_name)
        return TenantCreationForm(
            self.display_name, self.tenant_slug,
            FirstTenantAdmin(self.tenant_admin_display_name, self.tenant_admin_email, self.tenant_admin_preferred_language),
            self.time_zone, initial_logo,
        )


class TenantRegistrationRequest(TenantCreationRequest):
    password: NewPassword

    def registration_form(self) -> TenantRegistrationForm:
        created = self.form()
        return TenantRegistrationForm(
            created.display_name, created.tenant_slug, created.tenant_admin, self.password, created.time_zone, created.initial_logo
        )


class TenantRegistrationRejectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class TenantRegistrationResponse(BaseModel):
    tenant_slug: str
    display_name: str
    access_status: TenantAccessStatus


class TenantAccountRevisionRequest(BaseModel):
    """Only the fields sent are changed; a field sent as null is ignored. The address never changes."""

    model_config = ConfigDict(extra="forbid")

    display_name: TenantName | None = None
    access_status: TenantAccessStatus | None = None
    subscription_plan_id: UUID | None = None

    def sent_changes(self) -> TenantAccountChanges:
        return TenantAccountChanges(**self.model_dump(exclude_unset=True, exclude_none=True))


SubscriptionPlanName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAXIMUM_SUBSCRIPTION_PLAN_NAME_LENGTH)
]
# null is "no limit".
PlanLimitValue = Annotated[int, Field(ge=1, le=MAXIMUM_PLAN_LIMIT_VALUE)] | None


class SubscriptionPlanResponse(BaseModel):
    subscription_plan_id: UUID
    name_ar: str
    name_en: str
    max_active_employee_accounts: int | None
    max_complaints_per_month: int | None
    is_default: bool
    tenant_count: int

    @classmethod
    def from_plan(cls, entry: SubscriptionPlanWithTenantCount) -> "SubscriptionPlanResponse":
        plan = entry.plan
        return cls(
            subscription_plan_id=plan.subscription_plan_id, name_ar=plan.name_ar, name_en=plan.name_en,
            max_active_employee_accounts=plan.limit.max_active_employee_accounts,
            max_complaints_per_month=plan.limit.max_complaints_per_month,
            is_default=plan.is_default, tenant_count=entry.tenant_count,
        )


class SubscriptionPlanDefinitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name_ar: SubscriptionPlanName
    name_en: SubscriptionPlanName
    max_active_employee_accounts: PlanLimitValue
    max_complaints_per_month: PlanLimitValue

    def limit(self) -> SubscriptionPlanLimit:
        return SubscriptionPlanLimit(self.max_active_employee_accounts, self.max_complaints_per_month)


class SubscriptionPlanRevisionRequest(BaseModel):
    """Only the fields sent are changed. A limit sent as null becomes "no limit"; `is_default` accepts true only."""

    model_config = ConfigDict(extra="forbid")

    name_ar: SubscriptionPlanName | None = None
    name_en: SubscriptionPlanName | None = None
    max_active_employee_accounts: PlanLimitValue = None
    max_complaints_per_month: PlanLimitValue = None
    is_default: Literal[True] | None = None

    def sent_changes(self):
        from core_service.platform_administration.subscription_plan_management import SubscriptionPlanChanges

        sent = self.model_dump(exclude_unset=True)
        sent.pop("is_default", None)
        for name_field in ("name_ar", "name_en"):
            if sent.get(name_field) is None:
                sent.pop(name_field, None)
        return SubscriptionPlanChanges(**sent)


class ActiveTenantComplaintCountResponse(BaseModel):
    tenant_id: UUID
    tenant_slug: str
    display_name: str
    subscription_plan_id: UUID | None
    complaint_count: int


class PlatformDashboardResponse(BaseModel):
    """FR-03. `complaint_count` is the active tenants' complaints since they began: the sum of `active_tenants`."""

    registered_tenant_count: int
    active_tenant_count: int
    complaint_count: int
    active_tenants: list[ActiveTenantComplaintCountResponse]

    @classmethod
    def from_dashboard(cls, dashboard: PlatformDashboard) -> "PlatformDashboardResponse":
        return cls(
            registered_tenant_count=dashboard.registered_tenant_count,
            active_tenant_count=dashboard.active_tenant_count,
            complaint_count=dashboard.complaint_count,
            active_tenants=[
                ActiveTenantComplaintCountResponse(
                    tenant_id=row.tenant_id,
                    tenant_slug=row.tenant_slug,
                    display_name=row.display_name,
                    subscription_plan_id=row.subscription_plan_id,
                    complaint_count=row.complaint_count,
                )
                for row in dashboard.active_tenants
            ],
        )
