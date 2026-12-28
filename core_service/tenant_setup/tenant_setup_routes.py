"""HTTP routes of tenant setup: priority levels (ADR-016), departments (FR-05), complaint types (D17), the AI analysis settings (FR-36),
the organization's profile (FR-08), its look (FR-04) and what its address shows before login (`/public/tenant-branding`, and the logo). No business rules here.

Staff read the active entries (they need them to classify and route
complaints); every account, the customer included, reads the selectable complaint types. Defining, revising and listing inactive entries need a
tenant-admin-only permission (`permission_catalog.TENANT_ADMIN_ONLY_PERMISSION_CODES`).
`operation_id` and `tags` are fixed so the generated frontend client keeps
stable names (`PriorityLevelsApi.listPriorityLevels`, ...).
"""

from uuid import UUID

from fastapi import APIRouter, Depends, File, Request, Response, UploadFile, status

from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.authenticated_account_dependency import (
    get_authenticated_account,
    require_permission,
    require_tenant_staff_account,
)
from core_service.authentication.authentication_domain_errors import AccountLacksPermission
from core_service.authentication.permission_catalog import PermissionCode
from core_service.repositories.tenant_setup.ai_analysis_settings_repository import AiAnalysisSettingsReader
from core_service.repositories.tenant_setup.complaint_type_repository_protocols import ComplaintTypeReader
from core_service.repositories.tenant_setup.department_repository_protocols import DepartmentReader
from core_service.repositories.tenant_setup.priority_level_repository_protocols import PriorityLevelReader
from core_service.repositories.tenant_setup.tenant_branding_repository_protocols import TenantBrandingReader
from core_service.repositories.tenant_setup.tenant_profile_repository_protocols import TenantProfileReader
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import resolve_request_tenant
from core_service.tenant_setup.ai_analysis_settings_editing import AiAnalysisSettingsEditor
from core_service.tenant_setup.complaint_type_editing import ComplaintTypeEditor
from core_service.tenant_setup.complaint_type_selection import ComplaintTypeSelection
from core_service.tenant_setup.department_editing import DepartmentEditor
from core_service.tenant_setup.priority_level_editing import PriorityLevelEditor
from core_service.tenant_setup.public_tenant_branding import public_tenant_branding_of
from core_service.tenant_setup.tenant_branding import TENANT_LOGO_ROUTE, TenantBranding
from core_service.tenant_setup.tenant_branding_management import TenantBrandingManagement, TenantLogoReading
from core_service.tenant_setup.tenant_profile_editing import TenantProfileEditor
from core_service.tenant_setup.tenant_setup_dependencies import (
    get_ai_analysis_settings_editor,
    get_ai_analysis_settings_reader,
    get_complaint_type_editor,
    get_complaint_type_reader,
    get_complaint_type_selection,
    get_department_editor,
    get_department_reader,
    get_priority_level_editor,
    get_priority_level_reader,
    get_tenant_branding_management,
    get_tenant_branding_reader,
    get_tenant_logo_reading,
    get_tenant_profile_editor,
    get_tenant_profile_reader,
)
from core_service.tenant_setup.tenant_setup_schemas import (
    AiAnalysisSettingsResponse,
    AiAnalysisSettingsRevisionRequest,
    ComplaintTypeDefinitionRequest,
    ComplaintTypeResponse,
    ComplaintTypeRevisionRequest,
    DepartmentDefinitionRequest,
    DepartmentResponse,
    DepartmentRevisionRequest,
    PriorityLevelDefinitionRequest,
    PriorityLevelResponse,
    PriorityLevelRevisionRequest,
    PublicTenantBrandingResponse,
    TenantBrandColorRequest,
    TenantBrandingResponse,
    TenantProfileResponse,
    TenantProfileRevisionRequest,
    ranked_priority_level_responses,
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
    "/priority-levels",
    tags=[_PRIORITY_LEVELS_TAG],
    operation_id="list_priority_levels",
    response_model=list[PriorityLevelResponse],
)
def list_priority_levels(
    include_inactive: bool = False,
    account: AuthenticatedAccount = Depends(require_tenant_staff_account),
    priority_level_reader: PriorityLevelReader = Depends(get_priority_level_reader),
) -> list[PriorityLevelResponse]:
    _ensure_inactive_entries_are_for_their_manager(account, include_inactive, PermissionCode.PRIORITY_LEVELS_MANAGE)
    levels = (
        priority_level_reader.list_all_priority_levels()
        if include_inactive
        else priority_level_reader.list_active_priority_levels()
    )
    return ranked_priority_level_responses(levels)


@tenant_setup_router.post(
    "/priority-levels",
    tags=[_PRIORITY_LEVELS_TAG],
    operation_id="define_priority_level",
    status_code=status.HTTP_201_CREATED,
    response_model=list[PriorityLevelResponse],
)
def define_priority_level(
    request: PriorityLevelDefinitionRequest,
    _account: AuthenticatedAccount = Depends(require_permission(PermissionCode.PRIORITY_LEVELS_MANAGE)),
    priority_level_editor: PriorityLevelEditor = Depends(get_priority_level_editor),
) -> list[PriorityLevelResponse]:
    return ranked_priority_level_responses(priority_level_editor.define_priority_level(**request.model_dump()))


@tenant_setup_router.patch(
    "/priority-levels/{priority_level_id}",
    tags=[_PRIORITY_LEVELS_TAG],
    operation_id="revise_priority_level",
    response_model=list[PriorityLevelResponse],
)
def revise_priority_level(
    priority_level_id: UUID,
    request: PriorityLevelRevisionRequest,
    _account: AuthenticatedAccount = Depends(require_permission(PermissionCode.PRIORITY_LEVELS_MANAGE)),
    priority_level_editor: PriorityLevelEditor = Depends(get_priority_level_editor),
) -> list[PriorityLevelResponse]:
    return ranked_priority_level_responses(
        priority_level_editor.revise_priority_level(priority_level_id, request.sent_changes())
    )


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


@tenant_setup_router.post(
    "/departments",
    tags=[_DEPARTMENTS_TAG],
    operation_id="define_department",
    status_code=status.HTTP_201_CREATED,
    response_model=DepartmentResponse,
)
def define_department(
    request: DepartmentDefinitionRequest,
    _account: AuthenticatedAccount = Depends(require_permission(PermissionCode.DEPARTMENTS_MANAGE)),
    department_editor: DepartmentEditor = Depends(get_department_editor),
) -> DepartmentResponse:
    return DepartmentResponse.from_department(department_editor.define_department(**request.model_dump()))


@tenant_setup_router.patch(
    "/departments/{department_id}",
    tags=[_DEPARTMENTS_TAG],
    operation_id="revise_department",
    response_model=DepartmentResponse,
)
def revise_department(
    department_id: UUID,
    request: DepartmentRevisionRequest,
    _account: AuthenticatedAccount = Depends(require_permission(PermissionCode.DEPARTMENTS_MANAGE)),
    department_editor: DepartmentEditor = Depends(get_department_editor),
) -> DepartmentResponse:
    return DepartmentResponse.from_department(department_editor.revise_department(department_id, request.sent_changes()))


@tenant_setup_router.get(
    "/complaint-types",
    tags=[_COMPLAINT_TYPES_TAG],
    operation_id="list_complaint_types",
    response_model=list[ComplaintTypeResponse],
)
def list_complaint_types(
    include_inactive: bool = False,
    account: AuthenticatedAccount = Depends(get_authenticated_account),
    complaint_type_reader: ComplaintTypeReader = Depends(get_complaint_type_reader),
    complaint_type_selection: ComplaintTypeSelection = Depends(get_complaint_type_selection),
    department_reader: DepartmentReader = Depends(get_department_reader),
) -> list[ComplaintTypeResponse]:
    """Without `include_inactive`: the types a customer may choose (active, in an active department)."""
    _ensure_inactive_entries_are_for_their_manager(account, include_inactive, PermissionCode.COMPLAINT_TYPES_MANAGE)
    complaint_types = (
        complaint_type_reader.list_all_complaint_types()
        if include_inactive
        else complaint_type_selection.list_selectable_complaint_types()
    )
    return _complaint_type_responses(complaint_types, department_reader)


@tenant_setup_router.post(
    "/complaint-types",
    tags=[_COMPLAINT_TYPES_TAG],
    operation_id="define_complaint_type",
    status_code=status.HTTP_201_CREATED,
    response_model=ComplaintTypeResponse,
)
def define_complaint_type(
    request: ComplaintTypeDefinitionRequest,
    _account: AuthenticatedAccount = Depends(require_permission(PermissionCode.COMPLAINT_TYPES_MANAGE)),
    complaint_type_editor: ComplaintTypeEditor = Depends(get_complaint_type_editor),
    department_reader: DepartmentReader = Depends(get_department_reader),
) -> ComplaintTypeResponse:
    [response] = _complaint_type_responses(
        [complaint_type_editor.define_complaint_type(**request.model_dump())], department_reader
    )
    return response


@tenant_setup_router.patch(
    "/complaint-types/{complaint_type_id}",
    tags=[_COMPLAINT_TYPES_TAG],
    operation_id="revise_complaint_type",
    response_model=ComplaintTypeResponse,
)
def revise_complaint_type(
    complaint_type_id: UUID,
    request: ComplaintTypeRevisionRequest,
    _account: AuthenticatedAccount = Depends(require_permission(PermissionCode.COMPLAINT_TYPES_MANAGE)),
    complaint_type_editor: ComplaintTypeEditor = Depends(get_complaint_type_editor),
    department_reader: DepartmentReader = Depends(get_department_reader),
) -> ComplaintTypeResponse:
    [response] = _complaint_type_responses(
        [complaint_type_editor.revise_complaint_type(complaint_type_id, request.sent_changes())], department_reader
    )
    return response


def _complaint_type_responses(complaint_types, department_reader: DepartmentReader) -> list[ComplaintTypeResponse]:
    """Each type with its department's names (the foreign key keeps the department, active or not)."""
    department_by_id = {department.department_id: department for department in department_reader.list_all_departments()}
    return [ComplaintTypeResponse.from_complaint_type(item, department_by_id[item.department_id]) for item in complaint_types]


@tenant_setup_router.get(
    "/tenant/profile",
    tags=[_TENANT_PROFILE_TAG],
    operation_id="get_tenant_profile",
    response_model=TenantProfileResponse,
)
def get_tenant_profile(
    _account: AuthenticatedAccount = Depends(get_authenticated_account),
    tenant_profile_reader: TenantProfileReader = Depends(get_tenant_profile_reader),
) -> TenantProfileResponse:
    """Every account of the tenant reads it: the interface shows the organization's name."""
    return TenantProfileResponse.from_stored_profile(tenant_profile_reader.get_tenant_profile())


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


@tenant_setup_router.put(
    "/tenant/branding",
    tags=[_TENANT_BRANDING_TAG],
    operation_id="set_tenant_brand_color",
    response_model=TenantBrandingResponse,
)
def set_tenant_brand_color(
    body: TenantBrandColorRequest,
    request: Request,
    tenant: ResolvedTenant = Depends(resolve_request_tenant),
    account: AuthenticatedAccount = Depends(require_permission(PermissionCode.TENANT_BRANDING_MANAGE)),
    tenant_branding_management: TenantBrandingManagement = Depends(get_tenant_branding_management),
) -> TenantBrandingResponse:
    """`brand_color` None goes back to the platform's colour."""
    branding = tenant_branding_management.set_brand_color(account, body.brand_color)
    return TenantBrandingResponse(brand_color=branding.brand_color, logo_url=_logo_url(request, tenant, branding))


@tenant_setup_router.post(
    "/tenant/branding/logo",
    tags=[_TENANT_BRANDING_TAG],
    operation_id="replace_tenant_logo",
    response_model=TenantBrandingResponse,
)
def replace_tenant_logo(
    request: Request,
    file: UploadFile = File(...),
    tenant: ResolvedTenant = Depends(resolve_request_tenant),
    account: AuthenticatedAccount = Depends(require_permission(PermissionCode.TENANT_BRANDING_MANAGE)),
    tenant_branding_management: TenantBrandingManagement = Depends(get_tenant_branding_management),
) -> TenantBrandingResponse:
    """A PNG, JPEG or WebP image of at most 1 MB; it replaces the current logo."""
    branding = tenant_branding_management.replace_logo(account, file.file)
    return TenantBrandingResponse(brand_color=branding.brand_color, logo_url=_logo_url(request, tenant, branding))


@tenant_setup_router.delete(
    "/tenant/branding/logo",
    tags=[_TENANT_BRANDING_TAG],
    operation_id="remove_tenant_logo",
    response_model=TenantBrandingResponse,
)
def remove_tenant_logo(
    request: Request,
    tenant: ResolvedTenant = Depends(resolve_request_tenant),
    account: AuthenticatedAccount = Depends(require_permission(PermissionCode.TENANT_BRANDING_MANAGE)),
    tenant_branding_management: TenantBrandingManagement = Depends(get_tenant_branding_management),
) -> TenantBrandingResponse:
    """Back to the platform's icon."""
    branding = tenant_branding_management.remove_logo(account)
    return TenantBrandingResponse(brand_color=branding.brand_color, logo_url=_logo_url(request, tenant, branding))


def _logo_url(request: Request, tenant: ResolvedTenant, branding: TenantBranding) -> str | None:
    """The logo's public address, from its route (it names the tenant: an image is fetched without headers)."""
    if branding.logo is None:
        return None
    return request.app.url_path_for(
        "get_public_tenant_logo", tenant_slug=tenant.tenant_slug, logo_id=str(branding.logo.logo_id)
    )


@tenant_setup_router.put(
    "/tenant/profile",
    tags=[_TENANT_PROFILE_TAG],
    operation_id="revise_tenant_profile",
    response_model=TenantProfileResponse,
)
def revise_tenant_profile(
    request: TenantProfileRevisionRequest,
    account: AuthenticatedAccount = Depends(require_permission(PermissionCode.TENANT_PROFILE_MANAGE)),
    tenant_profile_editor: TenantProfileEditor = Depends(get_tenant_profile_editor),
) -> TenantProfileResponse:
    return TenantProfileResponse.from_stored_profile(
        tenant_profile_editor.revise_tenant_profile(
            request.to_profile(), account.account_id, keep_current_time_zone=request.time_zone is None
        )
    )


@tenant_setup_router.get(
    "/ai-analysis-settings",
    operation_id="get_ai_analysis_settings",
    tags=["ai-analysis-settings"],
    response_model=AiAnalysisSettingsResponse,
)
def get_ai_analysis_settings(
    _account: AuthenticatedAccount = Depends(require_permission(PermissionCode.AI_ANALYSIS_SETTINGS_MANAGE)),
    ai_analysis_settings_reader: AiAnalysisSettingsReader = Depends(get_ai_analysis_settings_reader),
) -> AiAnalysisSettingsResponse:
    return AiAnalysisSettingsResponse.from_settings(ai_analysis_settings_reader.get_ai_analysis_settings())


@tenant_setup_router.put(
    "/ai-analysis-settings",
    operation_id="revise_ai_analysis_settings",
    tags=["ai-analysis-settings"],
    response_model=AiAnalysisSettingsResponse,
)
def revise_ai_analysis_settings(
    request: AiAnalysisSettingsRevisionRequest,
    _account: AuthenticatedAccount = Depends(require_permission(PermissionCode.AI_ANALYSIS_SETTINGS_MANAGE)),
    ai_analysis_settings_editor: AiAnalysisSettingsEditor = Depends(get_ai_analysis_settings_editor),
) -> AiAnalysisSettingsResponse:
    return AiAnalysisSettingsResponse.from_settings(
        ai_analysis_settings_editor.revise_ai_analysis_settings(request.classification_confidence_threshold)
    )
