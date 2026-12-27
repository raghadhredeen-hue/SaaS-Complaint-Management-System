"""SQLAlchemy mapping of `tenant_branding` (migration 0022, FR-04): one row per tenant database, created by the migration."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, SmallInteger, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable

TENANT_BRANDING_ROW_ID = 1


class TenantBrandingRow(TenantDatabaseTable):
    __tablename__ = "tenant_branding"
    __table_args__ = (
        CheckConstraint(f"tenant_branding_id = {TENANT_BRANDING_ROW_ID}", name="tenant_branding_single_row"),
        CheckConstraint("brand_color ~ '^#[0-9A-F]{6}$'", name="tenant_branding_brand_color_format"),
        CheckConstraint("(logo_id IS NULL) = (logo_file_type IS NULL)", name="tenant_branding_logo_has_a_type"),
    )

    tenant_branding_id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    logo_id: Mapped[UUID | None] = mapped_column(Uuid)
    logo_file_type: Mapped[str | None] = mapped_column(String(8))
    brand_color: Mapped[str | None] = mapped_column(String(7))
    revised_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revised_by_account_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("user_accounts.user_account_id", ondelete="RESTRICT")
    )
