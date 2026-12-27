"""SQLAlchemy mapping of the directory database (migrations `data_layer/directory_db/versions/0001` and `0002`).

`DirectoryDatabaseTable` is the declarative parent of the directory tables only;
tenant tables use `TenantDatabaseTable`, because they live in other databases.
This file holds `tenants` and `super_admin_accounts` (FR-01), and, from migration 0003 (step 7b),
`subscription_plans` (FR-02), the platform's own email outbox and the platform log. A super admin's
email is unique without case (index `super_admin_accounts_email_unique` on `lower(email)`); so is each
name of a plan, and one plan at most is the default (functional and partial indexes of migration 0003).
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import CHAR, Boolean, CheckConstraint, DateTime, Enum, ForeignKey, Index, Integer, SmallInteger, String, Text, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from core_service.notifications_and_audit.email_notification_delivery import (
    MAXIMUM_EMAIL_NOTIFICATION_KIND_LENGTH,
    MAXIMUM_RECIPIENT_ADDRESS_LENGTH,
    EmailNotificationDeliveryStatus,
)
from core_service.platform_administration.platform_audit_log_entry import PlatformAction
from core_service.repositories.tenant_database_table_metadata import stored_enum_values
from core_service.subscription_limits.subscription_plan import MAXIMUM_SUBSCRIPTION_PLAN_NAME_LENGTH
from core_service.tenant_resolver.tenant_directory_entry import TenantAccessStatus, TenantRegistrationSource

MAXIMUM_TENANT_SLUG_LENGTH = 40
MAXIMUM_TENANT_DISPLAY_NAME_LENGTH = 120
MAXIMUM_SUPER_ADMIN_EMAIL_LENGTH = 254
MAXIMUM_SUPER_ADMIN_DISPLAY_NAME_LENGTH = 120


class DirectoryDatabaseTable(DeclarativeBase):
    pass


class TenantRow(DirectoryDatabaseTable):
    __tablename__ = "tenants"

    tenant_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    tenant_slug: Mapped[str] = mapped_column(String(MAXIMUM_TENANT_SLUG_LENGTH), unique=True)
    display_name: Mapped[str] = mapped_column(String(MAXIMUM_TENANT_DISPLAY_NAME_LENGTH))
    database_name: Mapped[str] = mapped_column(String(63), unique=True)
    access_status: Mapped[TenantAccessStatus] = mapped_column(
        Enum(TenantAccessStatus, name="tenant_access_status", values_callable=stored_enum_values)
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    registration_source: Mapped[TenantRegistrationSource] = mapped_column(  # migration 0002
        Enum(TenantRegistrationSource, name="tenant_registration_source", values_callable=stored_enum_values),
        server_default=TenantRegistrationSource.SUPER_ADMIN.value,
    )
    subscription_plan_id: Mapped[UUID] = mapped_column(  # migration 0003; set by register_tenant
        Uuid, ForeignKey("subscription_plans.subscription_plan_id", ondelete="RESTRICT")
    )


class SubscriptionPlanRow(DirectoryDatabaseTable):
    __tablename__ = "subscription_plans"
    __table_args__ = (
        CheckConstraint("max_active_employee_accounts > 0", name="subscription_plans_employee_limit_positive"),
        CheckConstraint("max_complaints_per_month > 0", name="subscription_plans_complaint_limit_positive"),
    )

    subscription_plan_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    name_ar: Mapped[str] = mapped_column(String(MAXIMUM_SUBSCRIPTION_PLAN_NAME_LENGTH))
    name_en: Mapped[str] = mapped_column(String(MAXIMUM_SUBSCRIPTION_PLAN_NAME_LENGTH))
    max_active_employee_accounts: Mapped[int | None] = mapped_column(Integer)
    max_complaints_per_month: Mapped[int | None] = mapped_column(Integer)
    is_default: Mapped[bool] = mapped_column(Boolean, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SuperAdminAccountRow(DirectoryDatabaseTable):
    __tablename__ = "super_admin_accounts"

    super_admin_account_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    email: Mapped[str] = mapped_column(String(MAXIMUM_SUPER_ADMIN_EMAIL_LENGTH))
    display_name: Mapped[str] = mapped_column(String(MAXIMUM_SUPER_ADMIN_DISPLAY_NAME_LENGTH))
    password_hash: Mapped[str] = mapped_column(Text)
    password_version: Mapped[int] = mapped_column(Integer, server_default="1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PlatformEmailNotificationDeliveryRow(DirectoryDatabaseTable):
    """The platform's outbox, read by the same relay as a tenant's (`row_class` of the outbox repository)."""

    __tablename__ = "platform_email_notification_deliveries"
    __table_args__ = (
        CheckConstraint("attempt_count >= 0", name="platform_email_deliveries_attempt_count_not_negative"),
        Index("platform_email_deliveries_by_status_and_due_time", "delivery_status", "next_attempt_at"),
    )

    email_notification_delivery_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    complaint_id: Mapped[UUID | None] = mapped_column(Uuid)  # always NULL: no platform email names a complaint
    email_notification_kind: Mapped[str] = mapped_column(String(MAXIMUM_EMAIL_NOTIFICATION_KIND_LENGTH))
    recipient_address: Mapped[str] = mapped_column(String(MAXIMUM_RECIPIENT_ADDRESS_LENGTH))
    email_subject: Mapped[str] = mapped_column(Text)
    html_body: Mapped[str] = mapped_column(Text)
    delivery_status: Mapped[EmailNotificationDeliveryStatus] = mapped_column(
        Enum(EmailNotificationDeliveryStatus, name="platform_email_notification_delivery_status",
             values_callable=stored_enum_values)
    )
    attempt_count: Mapped[int] = mapped_column(Integer)
    queued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_failure_reason: Mapped[str | None] = mapped_column(Text)


class PlatformAuditLogEntryRow(DirectoryDatabaseTable):
    __tablename__ = "platform_audit_log_entries"

    platform_audit_log_entry_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    platform_action: Mapped[PlatformAction] = mapped_column(
        Enum(PlatformAction, name="platform_action", values_callable=stored_enum_values)
    )
    performed_by_super_admin_account_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("super_admin_accounts.super_admin_account_id", ondelete="RESTRICT")
    )
    performed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    tenant_id: Mapped[UUID | None] = mapped_column(Uuid)
    subscription_plan_id: Mapped[UUID | None] = mapped_column(Uuid)
    action_details: Mapped[dict] = mapped_column(JSONB, server_default="{}")


class FailedSuperAdminLoginRow(DirectoryDatabaseTable):
    """The super admins' wrong passwords in a row, per email digest (directory migration 0004, step 21).

    The same columns as a tenant's `failed_logins` (`failed_login_tables.py`), so one repository serves both.
    """

    __tablename__ = "failed_super_admin_logins"

    email_digest: Mapped[str] = mapped_column(CHAR(64), primary_key=True)
    failed_count: Mapped[int] = mapped_column(SmallInteger)
    last_failed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class RegistrationRow(DirectoryDatabaseTable):
    """One accepted registration (a customer's or an organization's) and the digest of the address it came from
    (directory migration 0004, step 21): what `registration_limit.py` counts, for every tenant at once."""

    __tablename__ = "registrations"
    __table_args__ = (
        Index("registrations_by_address_and_time", "client_address_digest", "registration_kind", "registered_at"),
        CheckConstraint("registration_kind IN ('customer', 'tenant')", name="registrations_kind"),
    )

    registration_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    client_address_digest: Mapped[str] = mapped_column(CHAR(64))
    registration_kind: Mapped[str] = mapped_column(String(16))
    registered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
