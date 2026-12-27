"""SQLAlchemy mapping of `failed_logins` (tenant migration 0023, step 21): the wrong passwords in a row of each email.

The email is kept as its SHA-256 digest only. The super admins' count has the same columns in the directory
database (`FailedSuperAdminLoginRow`, directory migration 0004).
"""

from datetime import datetime

from sqlalchemy import CHAR, DateTime, SmallInteger
from sqlalchemy.orm import Mapped, mapped_column

from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable


class FailedLoginRow(TenantDatabaseTable):
    __tablename__ = "failed_logins"

    email_digest: Mapped[str] = mapped_column(CHAR(64), primary_key=True)
    failed_count: Mapped[int] = mapped_column(SmallInteger)
    last_failed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
