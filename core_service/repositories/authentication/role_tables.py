"""SQLAlchemy mapping of `roles` and `role_permissions` (migration 0015, FR-07). Only the repository uses it.

One role per tenant is the default (`is_default`; a partial unique index keeps it single). A role's
permission codes are rows of `role_permissions`, deleted with their role. `user_accounts.role_id`
refers to `roles` (RESTRICT): a role that employees have cannot be deleted.
"""

from uuid import UUID

from sqlalchemy import Boolean, ForeignKey, Index, String, Uuid, false, text
from sqlalchemy.orm import Mapped, mapped_column

from core_service.authentication.roles_and_permissions.role import MAXIMUM_ROLE_NAME_LENGTH
from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable

MAXIMUM_PERMISSION_CODE_LENGTH = 80


class RoleRow(TenantDatabaseTable):
    __tablename__ = "roles"
    __table_args__ = (Index("roles_single_default", "is_default", unique=True, postgresql_where=text("is_default")),)

    role_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    name_ar: Mapped[str] = mapped_column(String(MAXIMUM_ROLE_NAME_LENGTH))
    name_en: Mapped[str] = mapped_column(String(MAXIMUM_ROLE_NAME_LENGTH))
    is_default: Mapped[bool] = mapped_column(Boolean, server_default=false())


class RolePermissionRow(TenantDatabaseTable):
    __tablename__ = "role_permissions"

    role_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("roles.role_id", ondelete="CASCADE"), primary_key=True)
    permission_code: Mapped[str] = mapped_column(String(MAXIMUM_PERMISSION_CODE_LENGTH), primary_key=True)
