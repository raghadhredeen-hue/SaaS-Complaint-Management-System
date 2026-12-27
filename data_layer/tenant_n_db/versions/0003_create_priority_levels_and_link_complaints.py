"""Create priority_levels and link complaints to them (ADR-016).

The default levels (High / Medium / Low) are data, not schema: provisioning
seeds them from `priority_level.default_priority_levels()`, the only definition.

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None



def upgrade() -> None:
    op.create_table(
        "priority_levels",
        sa.Column("priority_level_id", sa.Uuid(), primary_key=True),
        sa.Column("name_ar", sa.String(60), nullable=False),
        sa.Column("name_en", sa.String(60), nullable=False),
        sa.Column("minimum_urgency_score", sa.Numeric(3, 2), nullable=False),
        sa.Column("trigger_keywords", postgresql.ARRAY(sa.Text()), nullable=False, server_default=sa.text("'{}'")),
        sa.Column("is_fallback_when_assessment_fails", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "minimum_urgency_score >= 0 AND minimum_urgency_score <= 1",
            name="priority_levels_minimum_urgency_score_range",
        ),
        sa.CheckConstraint(
            "is_active OR NOT is_fallback_when_assessment_fails",
            name="priority_levels_fallback_is_active",
        ),
    )
    op.execute(
        "ALTER TABLE priority_levels ADD CONSTRAINT priority_levels_distinct_active_minimum_urgency_score "
        "EXCLUDE USING btree (minimum_urgency_score WITH =) WHERE (is_active) DEFERRABLE INITIALLY IMMEDIATE"
    )
    op.execute(
        "ALTER TABLE priority_levels ADD CONSTRAINT priority_levels_single_fallback "
        "EXCLUDE USING btree (is_fallback_when_assessment_fails WITH =) "
        "WHERE (is_fallback_when_assessment_fails) DEFERRABLE INITIALLY IMMEDIATE"
    )

    op.add_column(
        "complaints",
        sa.Column(
            "priority_level_id",
            sa.Uuid(),
            sa.ForeignKey(
                "priority_levels.priority_level_id",
                name="complaints_priority_level_id_fkey",
                ondelete="RESTRICT",
            ),
            nullable=True,
        ),
    )
    op.create_index("complaints_priority_level_id_index", "complaints", ["priority_level_id"])


def downgrade() -> None:
    op.drop_index("complaints_priority_level_id_index", table_name="complaints")
    op.drop_column("complaints", "priority_level_id")
    op.drop_table("priority_levels")
