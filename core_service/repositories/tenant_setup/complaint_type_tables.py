"""SQLAlchemy mapping of `complaint_types` (migration 0026, D17). Only the repository uses it."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Uuid, func, true
from sqlalchemy.orm import Mapped, mapped_column

from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable
from core_service.tenant_setup.complaint_type import MAXIMUM_COMPLAINT_TYPE_NAME_LENGTH


class ComplaintTypeRow(TenantDatabaseTable):
    __tablename__ = "complaint_types"

    complaint_type_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    department_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("departments.department_id", ondelete="RESTRICT"))
    name_ar: Mapped[str] = mapped_column(String(MAXIMUM_COMPLAINT_TYPE_NAME_LENGTH))
    name_en: Mapped[str] = mapped_column(String(MAXIMUM_COMPLAINT_TYPE_NAME_LENGTH))
    priority_level_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("priority_levels.priority_level_id", ondelete="RESTRICT")
    )
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=true())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
