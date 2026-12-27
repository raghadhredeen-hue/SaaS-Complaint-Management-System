"""Add complaints.assigned_employee_account_id: the employee the tenant admin assigns (FR-17, basic version).

Who sees a complaint follows it (`complaint_visibility_scope.py`): the customer
who submitted it, the tenant admin, and the assigned employee only.

Revision ID: 0006
Revises: 0005
"""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "complaints",
        sa.Column(
            "assigned_employee_account_id",
            sa.Uuid(),
            sa.ForeignKey(
                "user_accounts.user_account_id", name="complaints_assigned_employee_account_id_fkey", ondelete="RESTRICT"
            ),
            nullable=True,
        ),
    )
    op.create_index("ix_complaints_assigned_employee_account_id", "complaints", ["assigned_employee_account_id"])


def downgrade() -> None:
    op.drop_index("ix_complaints_assigned_employee_account_id", table_name="complaints")
    op.drop_column("complaints", "assigned_employee_account_id")
