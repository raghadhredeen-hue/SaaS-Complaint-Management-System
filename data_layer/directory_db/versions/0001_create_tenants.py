"""Create tenants: which database belongs to which tenant, and whether it may be used (ADR-002).

Subscription plans and super admin accounts are added by FR-01 / FR-02.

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

tenant_access_status = postgresql.ENUM("active", "suspended", "subscription_expired", name="tenant_access_status")


def upgrade() -> None:
    op.create_table(
        "tenants",
        sa.Column("tenant_id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_slug", sa.String(40), nullable=False, unique=True),
        sa.Column("display_name", sa.String(120), nullable=False),
        sa.Column("database_name", sa.String(63), nullable=False, unique=True),
        sa.Column("access_status", tenant_access_status, nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("tenants")
    tenant_access_status.drop(op.get_bind())
