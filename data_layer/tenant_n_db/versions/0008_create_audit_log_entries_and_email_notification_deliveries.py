"""Create audit_log_entries (FR-23) and email_notification_deliveries, the email outbox (FR-22).

`audit_log_entries` is append-only, like `complaint_status_transitions`: a
trigger refuses UPDATE, DELETE and TRUNCATE. Its rows are written in the
transaction of the change they record.

`email_notification_deliveries` is the Transactional Outbox: a notification is
queued as `pending` in the change's transaction, and the relay process sends it
and records the outcome. Its rows are updated by the relay, so it is not
append-only.

Revision ID: 0008
Revises: 0007
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

# The literal values of this migration (the code reads its own definitions; a test compares both).
audit_log_action = postgresql.ENUM(
    "complaint_assigned_to_employee", "complaint_routed_to_department", "complaint_priority_level_assigned",
    name="audit_log_action",
)
email_notification_delivery_status = postgresql.ENUM(
    "pending", "sent", "failed", name="email_notification_delivery_status"
)
MAXIMUM_EMAIL_NOTIFICATION_KIND_LENGTH = 80
MAXIMUM_RECIPIENT_ADDRESS_LENGTH = 320


def upgrade() -> None:
    op.create_table(
        "audit_log_entries",
        sa.Column("audit_log_entry_id", sa.Uuid(), primary_key=True),
        sa.Column(
            "complaint_id",
            sa.Uuid(),
            sa.ForeignKey("complaints.complaint_id", name="audit_log_entries_complaint_id_fkey", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("audit_log_action", audit_log_action, nullable=False),
        sa.Column(
            "performed_by_account_id",
            sa.Uuid(),
            sa.ForeignKey("user_accounts.user_account_id",
                          name="audit_log_entries_performed_by_account_id_fkey", ondelete="RESTRICT"),
            nullable=True,  # null: the system (the AI result or the overdue analysis recovery)
        ),
        sa.Column("performed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("action_details", postgresql.JSONB(), nullable=False),
    )
    op.create_index("audit_log_entries_by_complaint_and_time", "audit_log_entries", ["complaint_id", "performed_at"])
    op.execute(
        """
        CREATE FUNCTION refuse_audit_log_entry_rewrite() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'audit_log_entries is append-only (FR-23)'
                USING ERRCODE = 'restrict_violation';
        END;
        $$
        """
    )
    op.execute(
        "CREATE TRIGGER audit_log_entries_refuse_update_or_delete "
        "BEFORE UPDATE OR DELETE ON audit_log_entries "
        "FOR EACH ROW EXECUTE FUNCTION refuse_audit_log_entry_rewrite()"
    )
    op.execute(
        "CREATE TRIGGER audit_log_entries_refuse_truncate "
        "BEFORE TRUNCATE ON audit_log_entries "
        "FOR EACH STATEMENT EXECUTE FUNCTION refuse_audit_log_entry_rewrite()"
    )

    op.create_table(
        "email_notification_deliveries",
        sa.Column("email_notification_delivery_id", sa.Uuid(), primary_key=True),
        sa.Column(
            "complaint_id",
            sa.Uuid(),
            sa.ForeignKey("complaints.complaint_id",
                          name="email_notification_deliveries_complaint_id_fkey", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column("email_notification_kind", sa.String(MAXIMUM_EMAIL_NOTIFICATION_KIND_LENGTH), nullable=False),
        sa.Column("recipient_address", sa.String(MAXIMUM_RECIPIENT_ADDRESS_LENGTH), nullable=False),
        sa.Column("email_subject", sa.Text(), nullable=False),
        sa.Column("html_body", sa.Text(), nullable=False),
        sa.Column("delivery_status", email_notification_delivery_status, nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("queued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_failure_reason", sa.Text(), nullable=True),
        sa.CheckConstraint("attempt_count >= 0", name="email_notification_deliveries_attempt_count_not_negative"),
    )
    op.create_index(
        "email_notification_deliveries_by_status_and_due_time",
        "email_notification_deliveries",
        ["delivery_status", "next_attempt_at"],
    )


def downgrade() -> None:
    op.drop_table("email_notification_deliveries")
    email_notification_delivery_status.drop(op.get_bind())
    op.drop_table("audit_log_entries")  # drops its triggers too
    op.execute("DROP FUNCTION refuse_audit_log_entry_rewrite()")
    audit_log_action.drop(op.get_bind())
