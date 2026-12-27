"""Subscription plans (FR-02, D11), the platform's own email outbox, and the platform log (step 7b).

- `subscription_plans`: an Arabic and an English name (each unique without case), the most active
  employees and complaints a month a tenant on the plan may have (NULL: no limit), and `is_default`,
  true for exactly one plan (`subscription_plans_single_default`). The starting plan "الأساسية" / "Basic"
  (10, 500) is the default.
- `tenants.subscription_plan_id`: every tenant is on one plan; the tenants that exist get "Basic". A plan
  tenants are on cannot be deleted (RESTRICT).
- `platform_email_notification_deliveries`: the outbox of the emails that belong to no tenant database
  (the email to a rejected registration, whose database is dropped). Same columns as a tenant's
  `email_notification_deliveries`, so the same relay sends them (ADR-019); `complaint_id` stays, always NULL.
- `platform_audit_log_entries`: every change a super admin makes (who, what, when, and the details
  at that time: names survive a deleted tenant or plan).

Revision ID: 0003
Revises: 0002
"""

from uuid import uuid4

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

platform_email_notification_delivery_status = postgresql.ENUM(
    "pending", "sent", "failed", name="platform_email_notification_delivery_status"
)
platform_action = postgresql.ENUM(
    "platform_set_up",
    "tenant_created", "tenant_registration_approved", "tenant_registration_rejected",
    "tenant_suspended", "tenant_reactivated", "tenant_renamed", "tenant_subscription_plan_changed",
    "subscription_plan_defined", "subscription_plan_revised", "subscription_plan_made_default", "subscription_plan_deleted",
    name="platform_action",
)


def upgrade() -> None:
    op.create_table(
        "subscription_plans",
        sa.Column("subscription_plan_id", sa.Uuid(), primary_key=True),
        sa.Column("name_ar", sa.String(80), nullable=False),
        sa.Column("name_en", sa.String(80), nullable=False),
        sa.Column("max_active_employee_accounts", sa.Integer(), nullable=True),
        sa.Column("max_complaints_per_month", sa.Integer(), nullable=True),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("max_active_employee_accounts > 0", name="subscription_plans_employee_limit_positive"),
        sa.CheckConstraint("max_complaints_per_month > 0", name="subscription_plans_complaint_limit_positive"),
    )
    op.create_index("subscription_plans_name_ar_key", "subscription_plans", [sa.text("lower(name_ar)")], unique=True)
    op.create_index("subscription_plans_name_en_key", "subscription_plans", [sa.text("lower(name_en)")], unique=True)
    op.create_index(
        "subscription_plans_single_default", "subscription_plans", ["is_default"], unique=True,
        postgresql_where=sa.text("is_default"),
    )
    basic_plan_id = uuid4()
    op.execute(
        sa.text(
            "INSERT INTO subscription_plans (subscription_plan_id, name_ar, name_en, max_active_employee_accounts, "
            "max_complaints_per_month, is_default) VALUES (:plan_id, 'الأساسية', 'Basic', 10, 500, true)"
        ).bindparams(plan_id=basic_plan_id)
    )
    op.add_column("tenants", sa.Column("subscription_plan_id", sa.Uuid(), nullable=True))
    op.execute(sa.text("UPDATE tenants SET subscription_plan_id = :plan_id").bindparams(plan_id=basic_plan_id))
    op.alter_column("tenants", "subscription_plan_id", nullable=False)
    op.create_foreign_key(
        "tenants_subscription_plan_id_fkey", "tenants", "subscription_plans",
        ["subscription_plan_id"], ["subscription_plan_id"], ondelete="RESTRICT",
    )

    op.create_table(
        "platform_email_notification_deliveries",
        sa.Column("email_notification_delivery_id", sa.Uuid(), primary_key=True),
        sa.Column("complaint_id", sa.Uuid(), nullable=True),
        sa.Column("email_notification_kind", sa.String(80), nullable=False),
        sa.Column("recipient_address", sa.String(320), nullable=False),
        sa.Column("email_subject", sa.Text(), nullable=False),
        sa.Column("html_body", sa.Text(), nullable=False),
        sa.Column("delivery_status", platform_email_notification_delivery_status, nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("queued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_failure_reason", sa.Text(), nullable=True),
        sa.CheckConstraint("attempt_count >= 0", name="platform_email_deliveries_attempt_count_not_negative"),
    )
    op.create_index(
        "platform_email_deliveries_by_status_and_due_time",
        "platform_email_notification_deliveries",
        ["delivery_status", "next_attempt_at"],
    )

    op.create_table(
        "platform_audit_log_entries",
        sa.Column("platform_audit_log_entry_id", sa.Uuid(), primary_key=True),
        sa.Column("platform_action", platform_action, nullable=False),
        sa.Column(
            "performed_by_super_admin_account_id", sa.Uuid(),
            sa.ForeignKey("super_admin_accounts.super_admin_account_id", ondelete="RESTRICT"), nullable=False,
        ),
        sa.Column("performed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("tenant_id", sa.Uuid(), nullable=True),
        sa.Column("subscription_plan_id", sa.Uuid(), nullable=True),
        sa.Column("action_details", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
    )
    op.create_index("platform_audit_log_entries_newest_first", "platform_audit_log_entries", [sa.text("performed_at DESC")])
    op.create_index(
        "platform_audit_log_entries_by_action", "platform_audit_log_entries",
        ["platform_action", sa.text("performed_at DESC")],
    )


def downgrade() -> None:
    op.drop_table("platform_audit_log_entries")
    platform_action.drop(op.get_bind())
    op.drop_table("platform_email_notification_deliveries")
    platform_email_notification_delivery_status.drop(op.get_bind())
    op.drop_constraint("tenants_subscription_plan_id_fkey", "tenants", type_="foreignkey")
    op.drop_column("tenants", "subscription_plan_id")
    op.drop_table("subscription_plans")
