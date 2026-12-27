"""Create complaint_status_transitions: append-only status transitions (FR-16, ADR-015).

A trigger refuses UPDATE, DELETE and TRUNCATE on the table, so no role and no
bug can rewrite a status transition. The audit log (FR-23) will use the same mechanism.

Revision ID: 0004
Revises: 0003
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

MAXIMUM_TRANSITION_REASON_LENGTH = 1000  # same value as complaint_status_transition.MAXIMUM_TRANSITION_REASON_LENGTH

# The enum type is created with the complaints table (migration 0002).
complaint_status = postgresql.ENUM(
    "new", "in_progress", "resolved", "closed", name="complaint_status", create_type=False
)


def upgrade() -> None:
    op.create_table(
        "complaint_status_transitions",
        sa.Column("complaint_status_transition_id", sa.Uuid(), primary_key=True),
        sa.Column(
            "complaint_id",
            sa.Uuid(),
            sa.ForeignKey("complaints.complaint_id", name="complaint_status_transitions_complaint_id_fkey",
                          ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("previous_status", complaint_status, nullable=True),
        sa.Column("new_status", complaint_status, nullable=False),
        sa.Column(
            "changed_by_account_id",
            sa.Uuid(),
            sa.ForeignKey("user_accounts.user_account_id",
                          name="complaint_status_transitions_changed_by_account_id_fkey", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("changed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("transition_reason", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "previous_status IS DISTINCT FROM new_status", name="complaint_status_transitions_status_changes"
        ),
        sa.CheckConstraint(
            f"char_length(transition_reason) <= {MAXIMUM_TRANSITION_REASON_LENGTH}",
            name="complaint_status_transitions_reason_length",
        ),
    )
    op.create_index(
        "complaint_status_transitions_by_complaint_and_time",
        "complaint_status_transitions",
        ["complaint_id", "changed_at"],
    )
    op.execute(
        """
        CREATE FUNCTION refuse_complaint_status_transition_rewrite() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'complaint_status_transitions is append-only (ADR-015)'
                USING ERRCODE = 'restrict_violation';
        END;
        $$
        """
    )
    op.execute(
        "CREATE TRIGGER complaint_status_transitions_refuse_update_or_delete "
        "BEFORE UPDATE OR DELETE ON complaint_status_transitions "
        "FOR EACH ROW EXECUTE FUNCTION refuse_complaint_status_transition_rewrite()"
    )
    op.execute(
        "CREATE TRIGGER complaint_status_transitions_refuse_truncate "
        "BEFORE TRUNCATE ON complaint_status_transitions "
        "FOR EACH STATEMENT EXECUTE FUNCTION refuse_complaint_status_transition_rewrite()"
    )


def downgrade() -> None:
    op.drop_table("complaint_status_transitions")  # drops its triggers too
    op.execute("DROP FUNCTION refuse_complaint_status_transition_rewrite()")
