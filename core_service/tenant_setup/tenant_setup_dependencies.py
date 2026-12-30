"""Wiring of tenant setup (DIP): the only place that picks the SQLAlchemy implementations.

Routes and other contexts ask for the interfaces through these FastAPI dependencies.
"""

from datetime import UTC, date, datetime

from fastapi import Depends

from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
from core_service.repositories.tenant_database_session import (
    PathTenantDatabaseSession,
    TenantDatabaseSession,
    get_domain_event_dispatcher,
)
from core_service.repositories.tenant_setup.ai_analysis_settings_repository import (
    AiAnalysisSettingsReader,
    SqlAlchemyAiAnalysisSettingsRepository,
)
from core_service.repositories.tenant_setup.complaint_type_repository import SqlAlchemyComplaintTypeRepository
from core_service.repositories.tenant_setup.complaint_type_repository_protocols import ComplaintTypeReader
from core_service.repositories.tenant_setup.department_repository import SqlAlchemyDepartmentRepository
from core_service.repositories.tenant_setup.department_repository_protocols import DepartmentReader
from core_service.repositories.tenant_setup.priority_level_repository import SqlAlchemyPriorityLevelRepository
from core_service.repositories.tenant_setup.priority_level_repository_protocols import PriorityLevelReader
from core_service.repositories.tenant_setup.tenant_branding_repository import SqlAlchemyTenantBrandingRepository
from core_service.repositories.tenant_setup.tenant_branding_repository_protocols import TenantBrandingReader
from core_service.repositories.tenant_setup.tenant_profile_repository import SqlAlchemyTenantProfileRepository
from core_service.repositories.tenant_setup.tenant_profile_repository_protocols import TenantProfileReader
from core_service.tenant_file_storage.tenant_file_storage_dependencies import (
    get_path_tenant_file_storage,
    get_tenant_file_storage,
)
from core_service.tenant_file_storage.tenant_file_storage_protocol import TenantFileStorage
from core_service.tenant_setup.ai_analysis_settings_editing import AiAnalysisSettingsEditor
from core_service.tenant_setup.complaint_type_editing import ComplaintTypeEditor
from core_service.tenant_setup.complaint_type_selection import ComplaintTypeSelection
from core_service.tenant_setup.department_editing import DepartmentEditor
from core_service.tenant_setup.priority_level_editing import PriorityLevelEditor
from core_service.tenant_setup.priority_level_set_validation import PriorityLevelSetValidator
from core_service.tenant_setup.tenant_branding_management import TenantBrandingManagement, TenantLogoReading
from core_service.tenant_setup.tenant_profile_editing import TenantProfileEditor
from core_service.tenant_setup.tenant_time_zone import tenant_today


def get_priority_level_reader(tenant_database_session: TenantDatabaseSession) -> PriorityLevelReader:
    return SqlAlchemyPriorityLevelRepository(tenant_database_session)


def get_priority_level_editor(tenant_database_session: TenantDatabaseSession) -> PriorityLevelEditor:
    return PriorityLevelEditor(
        priority_level_writer=SqlAlchemyPriorityLevelRepository(tenant_database_session),
        priority_level_set_validator=PriorityLevelSetValidator(),
    )


def get_department_reader(tenant_database_session: TenantDatabaseSession) -> DepartmentReader:
    return SqlAlchemyDepartmentRepository(tenant_database_session)


def get_department_editor(tenant_database_session: TenantDatabaseSession) -> DepartmentEditor:
    return DepartmentEditor(department_writer=SqlAlchemyDepartmentRepository(tenant_database_session))


def get_complaint_type_reader(tenant_database_session: TenantDatabaseSession) -> ComplaintTypeReader:
    return SqlAlchemyComplaintTypeRepository(tenant_database_session)


def get_complaint_type_selection(tenant_database_session: TenantDatabaseSession) -> ComplaintTypeSelection:
    return ComplaintTypeSelection(
        complaint_type_reader=SqlAlchemyComplaintTypeRepository(tenant_database_session),
        department_reader=SqlAlchemyDepartmentRepository(tenant_database_session),
    )


def get_complaint_type_editor(tenant_database_session: TenantDatabaseSession) -> ComplaintTypeEditor:
    return ComplaintTypeEditor(
        complaint_type_writer=SqlAlchemyComplaintTypeRepository(tenant_database_session),
        department_reader=SqlAlchemyDepartmentRepository(tenant_database_session),
        priority_level_reader=SqlAlchemyPriorityLevelRepository(tenant_database_session),
    )


def get_tenant_profile_reader(tenant_database_session: TenantDatabaseSession) -> TenantProfileReader:
    return SqlAlchemyTenantProfileRepository(tenant_database_session)


def get_tenant_profile_editor(
    tenant_database_session: TenantDatabaseSession,
    domain_event_dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
) -> TenantProfileEditor:
    return TenantProfileEditor(SqlAlchemyTenantProfileRepository(tenant_database_session), domain_event_dispatcher)


def get_tenant_today(tenant_profile_reader: TenantProfileReader = Depends(get_tenant_profile_reader)) -> date:
    """Today in the tenant's calendar (FR-34: what is overdue)."""
    return tenant_today(tenant_profile_reader.get_tenant_profile().profile.time_zone, datetime.now(UTC))


def get_tenant_time_zone(tenant_profile_reader: TenantProfileReader = Depends(get_tenant_profile_reader)) -> str:
    return tenant_profile_reader.get_tenant_profile().profile.time_zone



def get_tenant_branding_reader(tenant_database_session: TenantDatabaseSession) -> TenantBrandingReader:
    return SqlAlchemyTenantBrandingRepository(tenant_database_session)


def get_tenant_branding_management(
    tenant_database_session: TenantDatabaseSession,
    tenant_file_storage: TenantFileStorage = Depends(get_tenant_file_storage),
    domain_event_dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
) -> TenantBrandingManagement:
    return TenantBrandingManagement(
        SqlAlchemyTenantBrandingRepository(tenant_database_session), tenant_file_storage, domain_event_dispatcher
    )


def get_tenant_logo_reading(
    path_tenant_database_session: PathTenantDatabaseSession,
    tenant_file_storage: TenantFileStorage = Depends(get_path_tenant_file_storage),
) -> TenantLogoReading:
    """For the logo's public address: the tenant is the one its path names."""
    return TenantLogoReading(SqlAlchemyTenantBrandingRepository(path_tenant_database_session), tenant_file_storage)


def get_ai_analysis_settings_reader(tenant_database_session: TenantDatabaseSession) -> AiAnalysisSettingsReader:
    return SqlAlchemyAiAnalysisSettingsRepository(tenant_database_session)


def get_ai_analysis_settings_editor(tenant_database_session: TenantDatabaseSession) -> AiAnalysisSettingsEditor:
    return AiAnalysisSettingsEditor(SqlAlchemyAiAnalysisSettingsRepository(tenant_database_session))
