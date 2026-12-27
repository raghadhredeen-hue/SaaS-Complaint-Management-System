"""Internal comments, due dates and escalations (steps 10-12: FR-18, FR-34, FR-39).

- `complaint_internal_comments`: the staff's notes on a complaint; the customer never sees them.
  `edited_at` is set when the author changes the text in the minutes after writing it.
- `complaints.due_date` (a date in the tenant's calendar, no time) and `complaints.due_date_set_manually`:
  a due date set by hand is kept when the priority level changes; one taken from the level is recomputed.
- `priority_levels.due_within_days`: the days from submission to the default due date; NULL sets none.
- `complaint_escalations`: one row per escalation to the tenant admins (a record only, with no state).
- `audit_log_action` gets five labels; all of them name a complaint, so the CHECK on `complaint_id`
  does not change.
- The three new permission codes are given to the default role «موظف»; the tenant admin can remove them.

Downgrade: the tables, columns and role permissions are dropped; PostgreSQL cannot remove an enum
label, so the five audit labels stay.

Revision ID: 0018
Revises: 0017
"""

import sqlalchemy as sa
from alembic import op

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None

_NEW_AUDIT_ACTIONS = (
    "internal_comment_posted",
    "internal_comment_revised",
    "internal_comment_deleted",
    "complaint_due_date_set",
    "complaint_escalated",
)
_NEW_DEFAULT_ROLE_PERMISSION_CODES = (
    "complaint_internal_comments.write",
    "complaint_due_date.set",
    "complaint_escalations.raise",
)


def upgrade() -> None:
    for action in _NEW_AUDIT_ACTIONS:
        op.execute(f"ALTER TYPE audit_log_action ADD VALUE '{action}'")

    op.create_table(
        "complaint_internal_comments",
        sa.Column("internal_comment_id", sa.Uuid(), primary_key=True),
        sa.Column(
            "complaint_id", sa.Uuid(), sa.ForeignKey("complaints.complaint_id", ondelete="RESTRICT"), nullable=False
        ),
        sa.Column(
            "written_by_account_id",
            sa.Uuid(),
            sa.ForeignKey("user_accounts.user_account_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("comment_text", sa.String(2000), nullable=False),
        sa.Column("written_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("edited_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("length(btrim(comment_text)) > 0", name="complaint_internal_comments_text_not_blank"),
    )
    op.create_index(
        "complaint_internal_comments_by_complaint", "complaint_internal_comments", ["complaint_id", "written_at"]
    )

    op.create_table(
        "complaint_escalations",
        sa.Column("complaint_escalation_id", sa.Uuid(), primary_key=True),
        sa.Column(
            "complaint_id", sa.Uuid(), sa.ForeignKey("complaints.complaint_id", ondelete="RESTRICT"), nullable=False
        ),
        sa.Column(
            "escalated_by_account_id",
            sa.Uuid(),
            sa.ForeignKey("user_accounts.user_account_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("escalation_reason", sa.String(1000), nullable=False),
        sa.Column("escalated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("length(btrim(escalation_reason)) > 0", name="complaint_escalations_reason_not_blank"),
    )
    op.create_index("complaint_escalations_by_complaint", "complaint_escalations", ["complaint_id", "escalated_at"])

    op.add_column("complaints", sa.Column("due_date", sa.Date()))
    op.add_column(
        "complaints", sa.Column("due_date_set_manually", sa.Boolean(), nullable=False, server_default=sa.false())
    )
    op.add_column("priority_levels", sa.Column("due_within_days", sa.Integer()))
    op.create_check_constraint(
        "priority_levels_due_within_days_in_range",
        "priority_levels",
        "due_within_days IS NULL OR due_within_days BETWEEN 1 AND 365",
    )

    for code in _NEW_DEFAULT_ROLE_PERMISSION_CODES:
        op.execute(
            f"INSERT INTO role_permissions (role_id, permission_code) SELECT role_id, '{code}' FROM roles WHERE is_default"
        )


def downgrade() -> None:
    codes = ", ".join(f"'{code}'" for code in _NEW_DEFAULT_ROLE_PERMISSION_CODES)
    op.execute(f"DELETE FROM role_permissions WHERE permission_code IN ({codes})")
    op.drop_constraint("priority_levels_due_within_days_in_range", "priority_levels", type_="check")
    op.drop_column("priority_levels", "due_within_days")
    op.drop_column("complaints", "due_date_set_manually")
    op.drop_column("complaints", "due_date")
    op.drop_index("complaint_escalations_by_complaint", table_name="complaint_escalations")
    op.drop_table("complaint_escalations")
    op.drop_index("complaint_internal_comments_by_complaint", table_name="complaint_internal_comments")
    op.drop_table("complaint_internal_comments")
