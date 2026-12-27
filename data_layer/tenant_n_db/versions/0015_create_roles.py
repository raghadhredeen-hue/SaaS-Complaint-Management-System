"""Create roles and role_permissions, and give every employee a role (FR-07).

A role is a named choice among the employee's permissions, defined by the tenant admin. Every
tenant starts with one default role, «موظف» / "Employee", holding both employee permissions
(recording status transitions and documenting resolutions): existing employees get it, so
nothing they could do before changes. A partial unique index keeps the default role single.

`user_accounts.role_id` refers to `roles` (RESTRICT: a role that employees have cannot be
deleted), and a CHECK keeps it required for every employee and empty for other accounts.

Revision ID: 0015
Revises: 0014
"""

import sqlalchemy as sa
from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None

MAXIMUM_ROLE_NAME_LENGTH = 80
MAXIMUM_PERMISSION_CODE_LENGTH = 80
DEFAULT_ROLE_PERMISSION_CODES = ("complaint_status_transitions.record", "complaint_resolution.document")


def upgrade() -> None:
    op.create_table(
        "roles",
        sa.Column("role_id", sa.Uuid(), primary_key=True),
        sa.Column("name_ar", sa.String(MAXIMUM_ROLE_NAME_LENGTH), nullable=False),
        sa.Column("name_en", sa.String(MAXIMUM_ROLE_NAME_LENGTH), nullable=False),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index("roles_single_default", "roles", ["is_default"], unique=True, postgresql_where=sa.text("is_default"))
    op.create_table(
        "role_permissions",
        sa.Column("role_id", sa.Uuid(), sa.ForeignKey("roles.role_id", ondelete="CASCADE"), primary_key=True),
        sa.Column("permission_code", sa.String(MAXIMUM_PERMISSION_CODE_LENGTH), primary_key=True),
    )

    op.execute("INSERT INTO roles (role_id, name_ar, name_en, is_default) VALUES (gen_random_uuid(), 'موظف', 'Employee', true)")
    for code in DEFAULT_ROLE_PERMISSION_CODES:
        op.execute(f"INSERT INTO role_permissions (role_id, permission_code) SELECT role_id, '{code}' FROM roles WHERE is_default")

    op.add_column(
        "user_accounts",
        sa.Column(
            "role_id",
            sa.Uuid(),
            sa.ForeignKey("roles.role_id", ondelete="RESTRICT", name="user_accounts_role_id_fkey"),
            nullable=True,
        ),
    )
    op.create_index("ix_user_accounts_role_id", "user_accounts", ["role_id"])
    op.execute(
        "UPDATE user_accounts SET role_id = (SELECT role_id FROM roles WHERE is_default) WHERE account_type = 'tenant_employee'"
    )
    op.create_check_constraint(
        "user_accounts_employee_has_role",
        "user_accounts",
        "(account_type = 'tenant_employee') = (role_id IS NOT NULL)",
    )


def downgrade() -> None:
    op.drop_constraint("user_accounts_employee_has_role", "user_accounts", type_="check")
    op.drop_index("ix_user_accounts_role_id", table_name="user_accounts")
    op.drop_column("user_accounts", "role_id")
    op.drop_table("role_permissions")
    op.drop_index("roles_single_default", table_name="roles")
    op.drop_table("roles")
