"""`SqlAlchemyTenantProfileRepository`: implements the reader and the writer of the organization's profile (FR-08)."""

from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from core_service.repositories.tenant_setup.tenant_profile_tables import TENANT_PROFILE_ROW_ID, TenantProfileRow
from core_service.tenant_setup.tenant_profile import StoredTenantProfile, TenantProfile


class SqlAlchemyTenantProfileRepository:
    def __init__(self, tenant_database_session: Session) -> None:
        self._session = tenant_database_session

    def get_tenant_profile(self) -> StoredTenantProfile:
        return _stored_profile_of(self._session.get(TenantProfileRow, TENANT_PROFILE_ROW_ID))

    def lock_tenant_profile(self) -> StoredTenantProfile:
        return _stored_profile_of(self._session.get(TenantProfileRow, TENANT_PROFILE_ROW_ID, with_for_update=True))

    def save_tenant_profile(self, profile: TenantProfile, revised_at: datetime | None, revised_by_account_id: UUID | None) -> None:
        self._session.merge(
            TenantProfileRow(
                tenant_profile_id=TENANT_PROFILE_ROW_ID,
                organization_name_ar=profile.organization_name_ar,
                organization_name_en=profile.organization_name_en,
                contact_email=profile.contact_email,
                contact_phone_number=profile.contact_phone_number,
                postal_address=profile.postal_address,
                working_hours=profile.working_hours,
                time_zone=profile.time_zone,
                revised_at=revised_at,
                revised_by_account_id=revised_by_account_id,
            )
        )
        self._session.flush()


def _stored_profile_of(row: TenantProfileRow | None) -> StoredTenantProfile:
    if row is None:
        raise LookupError("The tenant database has no tenant_profile row; migration 0009 creates it.")
    return StoredTenantProfile(
        TenantProfile(
            organization_name_ar=row.organization_name_ar,
            organization_name_en=row.organization_name_en,
            contact_email=row.contact_email,
            contact_phone_number=row.contact_phone_number,
            postal_address=row.postal_address,
            working_hours=row.working_hours,
            time_zone=row.time_zone,
        ),
        revised_at=row.revised_at,
        revised_by_account_id=row.revised_by_account_id,
    )
