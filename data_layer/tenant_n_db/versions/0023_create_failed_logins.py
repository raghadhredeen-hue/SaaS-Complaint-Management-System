"""The wrong passwords in a row of each email, to lock its logins for a while (step 21, FR-25 hardening).

`failed_logins`: one row per email that failed recently, by its SHA-256 digest (never the address),
whether an account has it or not. Five failures in a row lock the email's logins for 15 minutes
(`login_attempt_limit.py`); a successful login deletes the row.

Downgrade: the table is dropped.

Revision ID: 0023
Revises: 0022
"""

import sqlalchemy as sa
from alembic import op

revision = "0023"
down_revision = "0022"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "failed_logins",
        sa.Column("email_digest", sa.CHAR(64), primary_key=True),
        sa.Column("failed_count", sa.SmallInteger(), nullable=False),
        sa.Column("last_failed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("locked_until", sa.DateTime(timezone=True)),
    )


def downgrade() -> None:
    op.drop_table("failed_logins")
