"""SQLAlchemy mapping of `tenant_profile` (migration 0009, FR-08): one row per tenant database, created by the migration."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, SmallInteger, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable
from core_service.tenant_setup.tenant_profile import (
    MAXIMUM_CONTACT_EMAIL_LENGTH,
    MAXIMUM_CONTACT_PHONE_NUMBER_LENGTH,
    MAXIMUM_ORGANIZATION_NAME_LENGTH,
    MAXIMUM_POSTAL_ADDRESS_LENGTH,
    MAXIMUM_WORKING_HOURS_LENGTH,
)

TENANT_PROFILE_ROW_ID = 1


class TenantProfileRow(TenantDatabaseTable):
    __tablename__ = "tenant_profile"
    __table_args__ = (CheckConstraint(f"tenant_profile_id = {TENANT_PROFILE_ROW_ID}", name="tenant_profile_single_row"),)

    tenant_profile_id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    organization_name_ar: Mapped[str | None] = mapped_column(String(MAXIMUM_ORGANIZATION_NAME_LENGTH))
    organization_name_en: Mapped[str | None] = mapped_column(String(MAXIMUM_ORGANIZATION_NAME_LENGTH))
    contact_email: Mapped[str | None] = mapped_column(String(MAXIMUM_CONTACT_EMAIL_LENGTH))
    contact_phone_number: Mapped[str | None] = mapped_column(String(MAXIMUM_CONTACT_PHONE_NUMBER_LENGTH))
    postal_address: Mapped[str | None] = mapped_column(String(MAXIMUM_POSTAL_ADDRESS_LENGTH))
    working_hours: Mapped[str | None] = mapped_column(String(MAXIMUM_WORKING_HOURS_LENGTH))
    time_zone: Mapped[str] = mapped_column(String(64), server_default="Asia/Damascus")  # migration 0016
    revised_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revised_by_account_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("user_accounts.user_account_id", ondelete="RESTRICT")
    )
