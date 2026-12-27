"""SQLAlchemy mapping of `password_reset_requests` (migration 0011, FR-27). Only the repository uses it."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Index, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from core_service.authentication.password_reset_request import EMAIL_DIGEST_LENGTH
from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable


class PasswordResetRequestRow(TenantDatabaseTable):
    __tablename__ = "password_reset_requests"
    __table_args__ = (Index("password_reset_requests_by_email_and_time", "requested_email_digest", "requested_at"),)

    password_reset_request_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    requested_email_digest: Mapped[str] = mapped_column(String(EMAIL_DIGEST_LENGTH))
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
