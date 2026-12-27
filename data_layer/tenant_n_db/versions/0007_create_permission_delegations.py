"""Create permission_delegations: the tenant admin lets chosen employees set complaint priorities.

Only codes in `DELEGABLE_PERMISSION_CODES` are ever stored (checked by
`PermissionDelegationEditor`); one row per employee and code.

Revision ID: 0007
Revises: 0006
"""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "permission_delegations",
        sa.Column("permission_delegation_id", sa.Uuid(), primary_key=True),
        sa.Column(
            "delegate_account_id",
            sa.Uuid(),
            sa.ForeignKey("user_accounts.user_account_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("permission_code", sa.String(80), nullable=False),
        sa.Column(
            "granted_by_account_id",
            sa.Uuid(),
            sa.ForeignKey("user_accounts.user_account_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("delegate_account_id", "permission_code", name="permission_delegations_one_per_code"),
    )
    op.create_index("ix_permission_delegations_delegate_account_id", "permission_delegations", ["delegate_account_id"])


def downgrade() -> None:
    op.drop_index("ix_permission_delegations_delegate_account_id", table_name="permission_delegations")
    op.drop_table("permission_delegations")
