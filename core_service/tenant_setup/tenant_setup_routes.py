"""HTTP routes of tenant setup: priority levels (ADR-016), departments (FR-05), complaint types (D17), the AI analysis settings (FR-36),
the organization's profile (FR-08), its look (FR-04) and what its address shows before login (`/public/tenant-branding`, and the logo). No business rules here.

Staff read the active entries (they need them to classify and route
complaints); every account, the customer included, reads the selectable complaint types. Defining, revising and listing inactive entries need a
tenant-admin-only permission (`permission_catalog.TENANT_ADMIN_ONLY_PERMISSION_CODES`).
`operation_id` and `tags` are fixed so the generated frontend client keeps
stable names (`PriorityLevelsApi.listPriorityLevels`, ...).
"""

from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response

from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.authenticated_account_dependency import (
    require_tenant_staff_account,
)
from core_service.authentication.authentication_domain_errors import AccountLacksPermission
from core_service.authentication.permission_catalog import PermissionCode
from core_service.repositories.tenant_setup.department_repository_protocols import DepartmentReader
from core_service.repositories.tenant_setup.tenant_branding_repository_protocols import TenantBrandingReader
from core_service.repositories.tenant_setup.tenant_profile_repository_protocols import TenantProfileReader
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import resolve_request_tenant
from core_service.tenant_setup.public_tenant_branding import public_tenant_branding_of
from core_service.tenant_setup.tenant_branding import TENANT_LOGO_ROUTE, TenantBranding
from core_service.tenant_setup.tenant_branding_management import TenantLogoReading
from core_service.tenant_setup.tenant_setup_dependencies import (
    get_department_reader,
    get_tenant_branding_reader,
    get_tenant_logo_reading,
    get_tenant_profile_reader,
)
from core_service.tenant_setup.tenant_setup_schemas import (
    DepartmentResponse,
    PublicTenantBrandingResponse,
)

# One router per routes file, named after it. Each route keeps its own tag, which names the service in the generated client.
tenant_setup_router = APIRouter()
_PRIORITY_LEVELS_TAG = "priority-levels"
_DEPARTMENTS_TAG = "departments"
_COMPLAINT_TYPES_TAG = "complaint-types"
_TENANT_PROFILE_TAG = "tenant-profile"
_TENANT_BRANDING_TAG = "tenant-branding"


def _ensure_inactive_entries_are_for_their_manager(
    account: AuthenticatedAccount, include_inactive: bool, manage_permission_code: PermissionCode
) -> None:
    if include_inactive and not account.has_permission(manage_permission_code):
        raise AccountLacksPermission(manage_permission_code)


@tenant_setup_router.get(
    "/departments",
    tags=[_DEPARTMENTS_TAG],
    operation_id="list_departments",
    response_model=list[DepartmentResponse],
)
def list_departments(
    include_inactive: bool = False,
    account: AuthenticatedAccount = Depends(require_tenant_staff_account),
    department_reader: DepartmentReader = Depends(get_department_reader),
) -> list[DepartmentResponse]:
    _ensure_inactive_entries_are_for_their_manager(account, include_inactive, PermissionCode.DEPARTMENTS_MANAGE)
    departments = (
        department_reader.list_all_departments() if include_inactive else department_reader.list_active_departments()
    )
    return [DepartmentResponse.from_department(department) for department in departments]


@tenant_setup_router.get(
    "/public/tenant-branding",
    tags=[_TENANT_BRANDING_TAG],
    operation_id="get_public_tenant_branding",
    response_model=PublicTenantBrandingResponse,
)
def get_public_tenant_branding(
    request: Request,
    tenant: ResolvedTenant = Depends(resolve_request_tenant),
    tenant_profile_reader: TenantProfileReader = Depends(get_tenant_profile_reader),
    tenant_branding_reader: TenantBrandingReader = Depends(get_tenant_branding_reader),
) -> PublicTenantBrandingResponse:
    """No login: the login page of the tenant's address shows it. An unknown address answers 404 (`tenant_not_found`)."""
    profile = tenant_profile_reader.get_tenant_profile().profile
    branding = tenant_branding_reader.get_tenant_branding().branding
    return PublicTenantBrandingResponse.from_branding(
        public_tenant_branding_of(profile, tenant.display_name, branding, _logo_url(request, tenant, branding))
    )


@tenant_setup_router.get(
    TENANT_LOGO_ROUTE,
    tags=[_TENANT_BRANDING_TAG],
    operation_id="get_public_tenant_logo",
    response_class=Response,
    responses={200: {"content": {"image/png": {}, "image/jpeg": {}, "image/webp": {}}, "description": "The logo."}},
)
def get_public_tenant_logo(
    logo_id: UUID, tenant_logo_reading: TenantLogoReading = Depends(get_tenant_logo_reading)
) -> Response:
    """No login (the login page and the emails show it). Only the current logo; its address changes with each upload,
    so it may be cached for good."""
    logo, content = tenant_logo_reading.open_current_logo(logo_id)
    with content:
        data = content.read()
    return Response(
        content=data,
        media_type=logo.file_type.content_type,
        headers={"Cache-Control": "public, max-age=31536000, immutable", "X-Content-Type-Options": "nosniff"},
    )


def _logo_url(request: Request, tenant: ResolvedTenant, branding: TenantBranding) -> str | None:
    """The logo's public address, from its route (it names the tenant: an image is fetched without headers)."""
    if branding.logo is None:
        return None
    return request.app.url_path_for(
        "get_public_tenant_logo", tenant_slug=tenant.tenant_slug, logo_id=str(branding.logo.logo_id)
    )
