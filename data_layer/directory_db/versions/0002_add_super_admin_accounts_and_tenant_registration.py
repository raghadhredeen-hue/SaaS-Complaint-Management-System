"""Super admin accounts, and tenants that register themselves (FR-01).

- `super_admin_accounts`: the platform owners. The first one is created once, from the
  platform setup page, while the table is empty; the email is unique without case.
- `tenant_access_status` gets `pending_approval`: a tenant that registered itself waits
  for a super admin's approval, and the Tenant Resolver refuses it until then.
- `tenants.registration_source`: who created the tenant. The tenants that exist were
  created by the platform (the demo seed), so they get `super_admin`.

Downgrade: PostgreSQL cannot remove an enum label, so `pending_approval` stays in the type.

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

tenant_registration_source = postgresql.ENUM("super_admin", "self_registration", name="tenant_registration_source")


def upgrade() -> None:
    op.execute("ALTER TYPE tenant_access_status ADD VALUE IF NOT EXISTS 'pending_approval'")
    tenant_registration_source.create(op.get_bind())
    op.add_column(
        "tenants",
        sa.Column("registration_source", tenant_registration_source, nullable=False, server_default="super_admin"),
    )
    op.create_table(
        "super_admin_accounts",
        sa.Column("super_admin_account_id", sa.Uuid(), primary_key=True),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("display_name", sa.String(120), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("password_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("super_admin_accounts_email_unique", "super_admin_accounts", [sa.text("lower(email)")], unique=True)


def downgrade() -> None:
    op.drop_index("super_admin_accounts_email_unique", table_name="super_admin_accounts")
    op.drop_table("super_admin_accounts")
    op.drop_column("tenants", "registration_source")
    tenant_registration_source.drop(op.get_bind())
