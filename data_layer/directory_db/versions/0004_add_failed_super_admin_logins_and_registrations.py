"""Step 21 hardening, in the directory database.

- `failed_super_admin_logins`: the super admins' wrong passwords in a row, per email digest; the same columns
  and rule as a tenant's `failed_logins` (five in a row lock the email's logins for 15 minutes).
- `registrations`: one row per accepted registration (a customer's in any tenant, or an organization's), with the
  SHA-256 digest of the network address it came from. At most 5 customers and 2 organizations from one address
  in an hour (`registration_limit.py`).

Downgrade: both tables are dropped.

Revision ID: 0004
Revises: 0003
"""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "failed_super_admin_logins",
        sa.Column("email_digest", sa.CHAR(64), primary_key=True),
        sa.Column("failed_count", sa.SmallInteger(), nullable=False),
        sa.Column("last_failed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("locked_until", sa.DateTime(timezone=True)),
    )
    op.create_table(
        "registrations",
        sa.Column("registration_id", sa.Uuid(), primary_key=True),
        sa.Column("client_address_digest", sa.CHAR(64), nullable=False),
        sa.Column("registration_kind", sa.String(16), nullable=False),
        sa.Column("registered_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("registration_kind IN ('customer', 'tenant')", name="registrations_kind"),
    )
    op.create_index(
        "registrations_by_address_and_time", "registrations", ["client_address_digest", "registration_kind", "registered_at"]
    )


def downgrade() -> None:
    op.drop_index("registrations_by_address_and_time", table_name="registrations")
    op.drop_table("registrations")
    op.drop_table("failed_super_admin_logins")
