"""Create ai_analysis_settings: one row per tenant database, seeded at provisioning (FR-36).

Revision ID: 0005
Revises: 0004
"""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ai_analysis_settings",
        sa.Column("ai_analysis_settings_id", sa.SmallInteger(), primary_key=True),
        sa.Column("classification_confidence_threshold", sa.Numeric(3, 2), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("ai_analysis_settings_id = 1", name="ai_analysis_settings_single_row"),
        sa.CheckConstraint(
            "classification_confidence_threshold >= 0 AND classification_confidence_threshold <= 1",
            name="ai_analysis_settings_threshold_range",
        ),
    )


def downgrade() -> None:
    op.drop_table("ai_analysis_settings")
