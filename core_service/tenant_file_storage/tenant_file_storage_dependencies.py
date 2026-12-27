"""Wiring of the tenant file storage (DIP): the only place that picks the local volume implementation."""

from fastapi import Depends, Request

from core_service.application_settings import ApplicationSettings
from core_service.tenant_file_storage.local_volume_tenant_file_storage import LocalVolumeTenantFileStorage
from core_service.tenant_file_storage.tenant_file_storage_protocol import TenantFileStorage
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import resolve_path_tenant, resolve_request_tenant


def tenant_file_storage_for(settings: ApplicationSettings, tenant: ResolvedTenant) -> TenantFileStorage:
    return LocalVolumeTenantFileStorage(settings.tenant_file_storage_directory, tenant.tenant_id)


def get_tenant_file_storage(
    request: Request, tenant: ResolvedTenant = Depends(resolve_request_tenant)
) -> TenantFileStorage:
    return tenant_file_storage_for(request.app.state.settings, tenant)


def get_path_tenant_file_storage(
    request: Request, tenant: ResolvedTenant = Depends(resolve_path_tenant)
) -> TenantFileStorage:
    """The files of the tenant a public address names in its path (its logo, FR-04)."""
    return tenant_file_storage_for(request.app.state.settings, tenant)
