"""Create departments and user_accounts (an employee belongs to one department, FR-06).

Departments come first because `user_accounts.department_id` references them.

Revision ID: 0001
Revises:
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

account_type = postgresql.ENUM("tenant_admin", "tenant_employee", "customer", name="account_type")
interface_language = postgresql.ENUM("ar", "en", name="interface_language")


def upgrade() -> None:
    op.create_table(
        "departments",
        sa.Column("department_id", sa.Uuid(), primary_key=True),
        sa.Column("name_ar", sa.String(80), nullable=False),
        sa.Column("name_en", sa.String(80), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    # Backs DepartmentEditor's rule "two active departments cannot share a name" when two requests race.
    for column in ("name_ar", "name_en"):
        op.create_index(
            f"departments_active_{column}_unique", "departments", [sa.text(f"lower({column})")],
            unique=True, postgresql_where=sa.text("is_active"),
        )

    op.create_table(
        "user_accounts",
        sa.Column("user_account_id", sa.Uuid(), primary_key=True),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("display_name", sa.String(120), nullable=False),
        sa.Column("account_type", account_type, nullable=False),
        sa.Column("preferred_language", interface_language, nullable=False, server_default="ar"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "department_id", sa.Uuid(),
            sa.ForeignKey("departments.department_id", name="user_accounts_department_id_fkey", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("user_accounts_email_unique", "user_accounts", [sa.text("lower(email)")], unique=True)


def downgrade() -> None:
    op.drop_table("user_accounts")
    op.drop_table("departments")
    interface_language.drop(op.get_bind())
    account_type.drop(op.get_bind())
