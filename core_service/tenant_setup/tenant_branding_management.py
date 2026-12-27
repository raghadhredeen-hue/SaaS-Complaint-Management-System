"""`TenantLogoReading`: serves the organization's current logo to anyone who knows its address (the login page,
the emails): only the current one is served.

Sprint 1: the logo comes from the organization's creation (FR-01). Setting the main colour and replacing or
removing the logo (`TenantBrandingManagement`, FR-04) return with the branding page (Sprint 2).
"""

import logging
from typing import BinaryIO
from uuid import UUID

from core_service.repositories.tenant_setup.tenant_branding_repository_protocols import (
    TenantBrandingReader,
)
from core_service.tenant_file_storage.tenant_file_storage_protocol import TenantFileNotFound, TenantFileStorage
from core_service.tenant_setup.tenant_branding import (
    TenantLogo,
)
from core_service.tenant_setup.tenant_setup_domain_errors import (
    TenantLogoNotFound,
)

logger = logging.getLogger(__name__)


class TenantLogoReading:
    """The current logo's file, for its public address (no login: the login page and the emails show it)."""

    def __init__(self, tenant_branding_reader: TenantBrandingReader, tenant_file_storage: TenantFileStorage) -> None:
        self._reader = tenant_branding_reader
        self._storage = tenant_file_storage

    def open_current_logo(self, logo_id: UUID) -> tuple[TenantLogo, BinaryIO]:
        logo = self._reader.get_tenant_branding().branding.logo
        if logo is None or logo.logo_id != logo_id:
            raise TenantLogoNotFound(logo_id)
        try:
            return logo, self._storage.open_file(logo.file_key)
        except TenantFileNotFound:
            logger.error("The file of logo %s is missing from the storage.", logo_id)
            raise TenantLogoNotFound(logo_id) from None
