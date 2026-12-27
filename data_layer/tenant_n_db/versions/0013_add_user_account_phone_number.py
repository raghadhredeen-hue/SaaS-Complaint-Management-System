"""Add user_accounts.phone_number (FR-26, FR-38): optional, given at registration or in the profile.

Revision ID: 0013
Revises: 0012
"""

import sqlalchemy as sa
from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None

MAXIMUM_PHONE_NUMBER_LENGTH = 30


def upgrade() -> None:
    op.add_column("user_accounts", sa.Column("phone_number", sa.String(MAXIMUM_PHONE_NUMBER_LENGTH), nullable=True))


def downgrade() -> None:
    op.drop_column("user_accounts", "phone_number")
