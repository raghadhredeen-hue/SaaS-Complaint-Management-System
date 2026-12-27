"""SQLAlchemy mapping of `complaint_internal_comments` (migration 0018, FR-18). Only the repository uses it."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from core_service.complaint_lifecycle.internal_comment import MAXIMUM_INTERNAL_COMMENT_LENGTH
from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable


class ComplaintInternalCommentRow(TenantDatabaseTable):
    __tablename__ = "complaint_internal_comments"
    __table_args__ = (Index("complaint_internal_comments_by_complaint", "complaint_id", "written_at"),)

    internal_comment_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    complaint_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("complaints.complaint_id", ondelete="RESTRICT"))
    written_by_account_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("user_accounts.user_account_id", ondelete="RESTRICT")
    )
    comment_text: Mapped[str] = mapped_column(String(MAXIMUM_INTERNAL_COMMENT_LENGTH))
    written_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    edited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
