"""SQLAlchemy mapping of `departments` (migration 0001). Only the repository uses it."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, String, Text, Uuid, func, true
from sqlalchemy.orm import Mapped, mapped_column

from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable
from core_service.tenant_setup.department import MAXIMUM_DEPARTMENT_NAME_LENGTH


class DepartmentRow(TenantDatabaseTable):
    __tablename__ = "departments"

    department_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    name_ar: Mapped[str] = mapped_column(String(MAXIMUM_DEPARTMENT_NAME_LENGTH))
    name_en: Mapped[str] = mapped_column(String(MAXIMUM_DEPARTMENT_NAME_LENGTH))
    description: Mapped[str] = mapped_column(Text, server_default="")
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=true())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
