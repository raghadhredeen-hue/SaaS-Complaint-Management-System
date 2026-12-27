"""The organization's time zone, and the monthly complaint limit email once a month (step 7b, FR-02, D11, R3).

- `tenant_profile.time_zone`: an IANA name; the organizations that exist get "Asia/Damascus". It sets
  where the plan month starts and the zone the organization's pages show times in.
- `complaints_submitted_at_idx`: the plan limit counts the complaints submitted since the month started.
- `monthly_complaint_limit_notices`: one row per month in which the tenant admins were emailed that the
  limit was reached, written with that email, so it is sent once a month only.

Revision ID: 0016
Revises: 0015
"""

import sqlalchemy as sa
from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "tenant_profile", sa.Column("time_zone", sa.String(64), nullable=False, server_default="Asia/Damascus")
    )
    op.create_index("complaints_submitted_at_idx", "complaints", ["submitted_at"])
    op.create_table(
        "monthly_complaint_limit_notices",
        sa.Column("month_starts_on", sa.Date(), primary_key=True),
        sa.Column("noticed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("monthly_complaint_limit_notices")
    op.drop_index("complaints_submitted_at_idx", table_name="complaints")
    op.drop_column("tenant_profile", "time_zone")
