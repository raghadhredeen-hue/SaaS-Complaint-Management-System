"""Create complaints, its status and analysis state types, and the reference number sequence.

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

complaint_status = postgresql.ENUM("new", "in_progress", "resolved", "closed", name="complaint_status")
department_routing_state = postgresql.ENUM(
    "awaiting_analysis", "routed_by_ai", "unclassified_needs_review", "routed_manually",
    name="department_routing_state",
)
priority_assignment_state = postgresql.ENUM(
    "awaiting_analysis", "assigned_by_ai", "defaulted_needs_review", "assigned_manually",
    name="priority_assignment_state",
)


def upgrade() -> None:
    op.execute("CREATE SEQUENCE complaint_reference_number_sequence")
    op.create_table(
        "complaints",
        sa.Column("complaint_id", sa.Uuid(), primary_key=True),
        sa.Column("reference_number", sa.String(20), nullable=False, unique=True),
        sa.Column(
            "customer_account_id", sa.Uuid(),
            sa.ForeignKey("user_accounts.user_account_id", name="complaints_customer_account_id_fkey", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("complaint_title", sa.String(200), nullable=False),
        sa.Column("complaint_description", sa.Text(), nullable=False),
        sa.Column("status", complaint_status, nullable=False),
        sa.Column("department_routing_state", department_routing_state, nullable=False),
        sa.Column(
            "department_id", sa.Uuid(),
            sa.ForeignKey("departments.department_id", name="complaints_department_id_fkey", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column("priority_assignment_state", priority_assignment_state, nullable=False),
        sa.Column("resolution_summary", sa.Text(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("complaints_customer_account_id_index", "complaints", ["customer_account_id"])
    op.create_index(
        "complaints_awaiting_analysis_by_submission_time", "complaints", ["submitted_at"],
        postgresql_where=sa.text("priority_assignment_state = 'awaiting_analysis'"),
    )


def downgrade() -> None:
    op.drop_table("complaints")
    op.execute("DROP SEQUENCE complaint_reference_number_sequence")
    for enum_type in (priority_assignment_state, department_routing_state, complaint_status):
        enum_type.drop(op.get_bind())
