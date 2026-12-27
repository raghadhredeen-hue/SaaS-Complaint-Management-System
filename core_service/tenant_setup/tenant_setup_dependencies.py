"""Wiring of tenant setup (DIP): the only place that picks the SQLAlchemy implementations.

Routes and other contexts ask for the interfaces through these FastAPI dependencies.
"""


from fastapi import Depends

from core_service.repositories.tenant_database_session import (
    PathTenantDatabaseSession,
    TenantDatabaseSession,
)
from core_service.repositories.tenant_setup.department_repository import SqlAlchemyDepartmentRepository
from core_service.repositories.tenant_setup.department_repository_protocols import DepartmentReader
from core_service.repositories.tenant_setup.tenant_branding_repository import SqlAlchemyTenantBrandingRepository
from core_service.repositories.tenant_setup.tenant_branding_repository_protocols import TenantBrandingReader
from core_service.repositories.tenant_setup.tenant_profile_repository import SqlAlchemyTenantProfileRepository
from core_service.repositories.tenant_setup.tenant_profile_repository_protocols import TenantProfileReader
from core_service.tenant_file_storage.tenant_file_storage_dependencies import (
    get_path_tenant_file_storage,
)
from core_service.tenant_file_storage.tenant_file_storage_protocol import TenantFileStorage
from core_service.tenant_setup.tenant_branding_management import TenantLogoReading


def get_department_reader(tenant_database_session: TenantDatabaseSession) -> DepartmentReader:
    return SqlAlchemyDepartmentRepository(tenant_database_session)


def get_tenant_profile_reader(tenant_database_session: TenantDatabaseSession) -> TenantProfileReader:
    return SqlAlchemyTenantProfileRepository(tenant_database_session)



def get_tenant_branding_reader(tenant_database_session: TenantDatabaseSession) -> TenantBrandingReader:
    return SqlAlchemyTenantBrandingRepository(tenant_database_session)


def get_tenant_logo_reading(
    path_tenant_database_session: PathTenantDatabaseSession,
    tenant_file_storage: TenantFileStorage = Depends(get_path_tenant_file_storage),
) -> TenantLogoReading:
    """For the logo's public address: the tenant is the one its path names."""
    return TenantLogoReading(SqlAlchemyTenantBrandingRepository(path_tenant_database_session), tenant_file_storage)
