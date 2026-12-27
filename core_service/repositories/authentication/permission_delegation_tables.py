"""SQLAlchemy mapping of `permission_delegations` (migration 0007). Only the repository uses it."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable

MAXIMUM_PERMISSION_CODE_LENGTH = 80


class PermissionDelegationRow(TenantDatabaseTable):
    __tablename__ = "permission_delegations"
    __table_args__ = (
        UniqueConstraint("delegate_account_id", "permission_code", name="permission_delegations_one_per_code"),
    )

    permission_delegation_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    delegate_account_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("user_accounts.user_account_id", ondelete="RESTRICT"), index=True
    )
    permission_code: Mapped[str] = mapped_column(String(MAXIMUM_PERMISSION_CODE_LENGTH))
    granted_by_account_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("user_accounts.user_account_id", ondelete="RESTRICT")
    )
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
