"""The customer's rating of a resolution (step 13, FR-32).

- `complaint_resolution_ratings`: one row per rated resolution, 1 to 5 with an optional comment.
  `resolved_transition_id` is the `→ resolved` transition rated, and is unique: a resolution is
  rated once, and a complaint reopened and resolved again can be rated again.
- `audit_log_action` gets `resolution_rated`; it names a complaint, so the CHECK on `complaint_id`
  does not change.

Downgrade: the table is dropped; PostgreSQL cannot remove an enum label, so the audit label stays.

Revision ID: 0019
Revises: 0018
"""

import sqlalchemy as sa
from alembic import op

revision = "0019"
down_revision = "0018"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TYPE audit_log_action ADD VALUE 'resolution_rated'")
    op.create_table(
        "complaint_resolution_ratings",
        sa.Column("resolution_rating_id", sa.Uuid(), primary_key=True),
        sa.Column(
            "complaint_id", sa.Uuid(), sa.ForeignKey("complaints.complaint_id", ondelete="RESTRICT"), nullable=False
        ),
        sa.Column(
            "resolved_transition_id",
            sa.Uuid(),
            sa.ForeignKey("complaint_status_transitions.complaint_status_transition_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "rated_by_account_id",
            sa.Uuid(),
            sa.ForeignKey("user_accounts.user_account_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("resolution_rating", sa.SmallInteger(), nullable=False),
        sa.Column("rating_comment", sa.String(1000)),
        sa.Column("rated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("resolution_rating BETWEEN 1 AND 5", name="complaint_resolution_ratings_rating_in_range"),
        sa.UniqueConstraint("resolved_transition_id", name="complaint_resolution_ratings_one_per_resolution"),
    )
    op.create_index(
        "complaint_resolution_ratings_by_complaint", "complaint_resolution_ratings", ["complaint_id", "rated_at"]
    )


def downgrade() -> None:
    op.drop_index("complaint_resolution_ratings_by_complaint", table_name="complaint_resolution_ratings")
    op.drop_table("complaint_resolution_ratings")
