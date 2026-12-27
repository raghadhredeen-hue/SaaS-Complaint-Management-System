"""The extracted details (FR-40) and the possible duplicate of each complaint.

- `complaints.extracted_complaint_details`: the dates, amounts and numbers the AI Microservice
  found in the title and description, as a JSONB list of `{"detail_kind", "detail_text"}` in
  order of appearance. NULL until an analysis with the extraction step arrives (and for the
  complaints analysed before it); an empty list when it found nothing.
- `complaints.possible_duplicate_of_complaint_id`: the earlier complaint of the same customer
  whose text embedding is at least 0.90 similar, set when an embedding is stored. When that
  complaint is deleted, the mark goes with it (SET NULL).

Downgrade: both columns are dropped.

Revision ID: 0025
Revises: 0024
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0025"
down_revision = "0024"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("complaints", sa.Column("extracted_complaint_details", postgresql.JSONB(), nullable=True))
    op.add_column(
        "complaints",
        sa.Column(
            "possible_duplicate_of_complaint_id",
            sa.Uuid(),
            sa.ForeignKey("complaints.complaint_id", ondelete="SET NULL", name="complaints_possible_duplicate_of_fkey"),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_constraint("complaints_possible_duplicate_of_fkey", "complaints", type_="foreignkey")
    op.drop_column("complaints", "possible_duplicate_of_complaint_id")
    op.drop_column("complaints", "extracted_complaint_details")
