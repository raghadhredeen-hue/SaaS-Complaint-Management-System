"""Let the audit log record the employee accounts the tenant admin creates and edits (FR-06).

`audit_log_action` gets `employee_account_created` and `employee_account_revised`. Like
`tenant_profile_revised`, they name no complaint, so the CHECK that keeps `complaint_id`
required for every complaint action now lists the three.

The invitation email needs no change: `email_notification_kind` is a text column.

Downgrade: PostgreSQL cannot remove an enum label, so both labels stay in the type; restoring
the CHECK fails while employee account actions are recorded.

Revision ID: 0014
Revises: 0013
"""

from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TYPE audit_log_action ADD VALUE 'employee_account_created'")
    op.execute("ALTER TYPE audit_log_action ADD VALUE 'employee_account_revised'")
    op.drop_constraint("audit_log_entries_complaint_actions_name_a_complaint", "audit_log_entries", type_="check")
    # Compared as text: a new enum label cannot be used as a label in the transaction that adds it.
    op.create_check_constraint(
        "audit_log_entries_complaint_actions_name_a_complaint",
        "audit_log_entries",
        "complaint_id IS NOT NULL OR audit_log_action::text IN "
        "('employee_account_created', 'employee_account_revised', 'tenant_profile_revised')",
    )


def downgrade() -> None:
    op.drop_constraint("audit_log_entries_complaint_actions_name_a_complaint", "audit_log_entries", type_="check")
    op.create_check_constraint(
        "audit_log_entries_complaint_actions_name_a_complaint",
        "audit_log_entries",
        "complaint_id IS NOT NULL OR audit_log_action::text IN ('tenant_profile_revised')",
    )
