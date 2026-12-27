"""SQLAlchemy mapping of `user_accounts` (migration 0001; `password_version` 0010; `phone_number` 0013; `role_id` 0015).
Only the repository uses it.

`departments` and `roles` are referenced by name (see `tenant_database_table_metadata.py`).
The email is unique without case (index `user_accounts_email_unique` on `lower(email)`).
Every employee has a role (CHECK `user_accounts_employee_has_role`); a role that employees have
cannot be deleted (RESTRICT).
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text, Uuid, func, true
from sqlalchemy.orm import Mapped, mapped_column

from core_service.authentication.account_type import AccountType
from core_service.authentication.user_accounts.user_account import (
    MAXIMUM_DISPLAY_NAME_LENGTH,
    MAXIMUM_EMAIL_LENGTH,
    MAXIMUM_PHONE_NUMBER_LENGTH,
    InterfaceLanguage,
)
from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable, stored_enum_values


class UserAccountRow(TenantDatabaseTable):
    __tablename__ = "user_accounts"

    user_account_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    email: Mapped[str] = mapped_column(String(MAXIMUM_EMAIL_LENGTH))
    password_hash: Mapped[str] = mapped_column(Text)
    display_name: Mapped[str] = mapped_column(String(MAXIMUM_DISPLAY_NAME_LENGTH))
    account_type: Mapped[AccountType] = mapped_column(
        Enum(AccountType, name="account_type", values_callable=stored_enum_values)
    )
    preferred_language: Mapped[InterfaceLanguage] = mapped_column(
        Enum(InterfaceLanguage, name="interface_language", values_callable=stored_enum_values)
    )
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=true())
    department_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("departments.department_id", ondelete="RESTRICT")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    password_version: Mapped[int] = mapped_column(Integer, server_default="1")  # migration 0010
    phone_number: Mapped[str | None] = mapped_column(String(MAXIMUM_PHONE_NUMBER_LENGTH))  # migration 0013
    role_id: Mapped[UUID | None] = mapped_column(  # migration 0015
        Uuid, ForeignKey("roles.role_id", ondelete="RESTRICT", name="user_accounts_role_id_fkey"), index=True
    )
