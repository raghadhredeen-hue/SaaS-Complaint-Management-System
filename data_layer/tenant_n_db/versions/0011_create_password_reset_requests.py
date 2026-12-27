"""Create password_reset_requests (FR-27): the log that limits how often a reset link is emailed to one address.

Two links at most, two minutes apart, then 24 hours after the last
(`password_reset_request_limit.py`). The address is kept as its SHA-256 digest.

Revision ID: 0011
Revises: 0010
"""

import sqlalchemy as sa
from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None

EMAIL_DIGEST_LENGTH = 64


def upgrade() -> None:
    op.create_table(
        "password_reset_requests",
        sa.Column("password_reset_request_id", sa.Uuid(), primary_key=True),
        sa.Column("requested_email_digest", sa.String(EMAIL_DIGEST_LENGTH), nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "password_reset_requests_by_email_and_time", "password_reset_requests", ["requested_email_digest", "requested_at"]
    )


def downgrade() -> None:
    op.drop_index("password_reset_requests_by_email_and_time", table_name="password_reset_requests")
    op.drop_table("password_reset_requests")
