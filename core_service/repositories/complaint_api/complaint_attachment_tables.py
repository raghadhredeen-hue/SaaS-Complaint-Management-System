"""SQLAlchemy mapping of `complaint_attachments` (migration 0017, FR-30). Only the repository uses it.

The file itself is not in the database: it is in the tenant's file storage,
under a key built from the two ids (`complaint_attachment_file_key`).
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Index, Integer, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from core_service.complaint_api.complaint_attachment import MAXIMUM_COMPLAINT_ATTACHMENT_FILE_NAME_LENGTH
from core_service.complaint_api.complaint_attachment_file_types import ComplaintAttachmentFileType
from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable, stored_enum_values


class ComplaintAttachmentRow(TenantDatabaseTable):
    __tablename__ = "complaint_attachments"
    __table_args__ = (Index("complaint_attachments_by_complaint", "complaint_id", "uploaded_at"),)

    complaint_attachment_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    complaint_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("complaints.complaint_id", ondelete="RESTRICT"))
    file_name: Mapped[str] = mapped_column(String(MAXIMUM_COMPLAINT_ATTACHMENT_FILE_NAME_LENGTH))
    file_type: Mapped[ComplaintAttachmentFileType] = mapped_column(
        Enum(ComplaintAttachmentFileType, name="complaint_attachment_file_type", values_callable=stored_enum_values)
    )
    size_in_bytes: Mapped[int] = mapped_column(Integer)
    uploaded_by_account_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("user_accounts.user_account_id", ondelete="RESTRICT")
    )
    uploaded_by_customer: Mapped[bool] = mapped_column(Boolean)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
