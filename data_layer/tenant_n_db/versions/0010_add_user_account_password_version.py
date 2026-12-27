"""Add user_accounts.password_version (FR-27): one number that a password reset raises.

Access tokens and password reset links carry the version they were issued for.
A reset raises it, so the link works once, and every access token issued
before the reset stops working (the account is logged out everywhere). The
anti-duplication map names this column as the one mechanism for both.

Revision ID: 0010
Revises: 0009
"""

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("user_accounts", sa.Column("password_version", sa.Integer(), server_default="1", nullable=False))
    op.create_check_constraint("user_accounts_password_version_positive", "user_accounts", "password_version >= 1")


def downgrade() -> None:
    op.drop_constraint("user_accounts_password_version_positive", "user_accounts", type_="check")
    op.drop_column("user_accounts", "password_version")
