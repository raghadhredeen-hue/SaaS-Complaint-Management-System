"""`SqlAlchemyTenantBrandingRepository`: implements the reader and the writer of the organization's look (FR-04)."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import update
from sqlalchemy.orm import Session

from core_service.repositories.tenant_setup.tenant_branding_tables import TENANT_BRANDING_ROW_ID, TenantBrandingRow
from core_service.tenant_setup.tenant_branding import (
    StoredTenantBranding,
    TenantBranding,
    TenantLogo,
    TenantLogoFileType,
)


class SqlAlchemyTenantBrandingRepository:
    def __init__(self, tenant_database_session: Session) -> None:
        self._session = tenant_database_session

    def get_tenant_branding(self) -> StoredTenantBranding:
        return _stored_branding_of(self._session.get(TenantBrandingRow, TENANT_BRANDING_ROW_ID))

    def lock_tenant_branding(self) -> StoredTenantBranding:
        return _stored_branding_of(self._session.get(TenantBrandingRow, TENANT_BRANDING_ROW_ID, with_for_update=True))

    def save_tenant_branding(
        self,
        branding: TenantBranding,
        revised_at: datetime | None,
        revised_by_account_id: UUID | None,
    ) -> None:
        self._session.execute(
            update(TenantBrandingRow)
            .where(TenantBrandingRow.tenant_branding_id == TENANT_BRANDING_ROW_ID)
            .values(
                logo_id=branding.logo.logo_id if branding.logo else None,
                logo_file_type=branding.logo.file_type.value if branding.logo else None,
                brand_color=branding.brand_color,
                revised_at=revised_at,
                revised_by_account_id=revised_by_account_id,
            )
            .execution_options(synchronize_session="fetch")
        )


def _stored_branding_of(row: TenantBrandingRow | None) -> StoredTenantBranding:
    if row is None:
        raise LookupError("The tenant database has no tenant_branding row; migration 0022 creates it.")
    logo = TenantLogo(row.logo_id, TenantLogoFileType(row.logo_file_type)) if row.logo_id is not None else None
    return StoredTenantBranding(TenantBranding(logo, row.brand_color), row.revised_at, row.revised_by_account_id)
