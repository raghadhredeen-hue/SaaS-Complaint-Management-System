"""The complaint form (step 14, FR-09, ADR-017).

- `complaint_form_versions`: each save of the form by the tenant admin is a version; `definition` (JSONB)
  holds its fields in order. One version is `published` (a partial unique index); the earlier ones are
  `archived` and kept for the complaints submitted with them.
- `complaints.form_version_id` (the version filled) and `complaints.form_answers` (JSONB, by field key),
  with one GIN index on the answers, as ADR-017 decides. A complaint without a form keeps both NULL.

Downgrade: the columns, the index, the table and its type are dropped.

Revision ID: 0020
Revises: 0019
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0020"
down_revision = "0019"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "complaint_form_versions",
        sa.Column("complaint_form_version_id", sa.Uuid(), primary_key=True),
        sa.Column("version_number", sa.Integer(), nullable=False, unique=True),
        sa.Column(
            "status", sa.Enum("published", "archived", name="complaint_form_version_status"), nullable=False
        ),
        sa.Column("definition", postgresql.JSONB(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column(
            "published_by_account_id",
            sa.Uuid(),
            sa.ForeignKey("user_accounts.user_account_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.CheckConstraint("version_number > 0", name="complaint_form_versions_number_is_positive"),
    )
    op.create_index(
        "complaint_form_versions_single_published", "complaint_form_versions", ["status"], unique=True,
        postgresql_where=sa.text("status = 'published'"),
    )
    op.add_column(
        "complaints",
        sa.Column(
            "form_version_id",
            sa.Uuid(),
            sa.ForeignKey(
                "complaint_form_versions.complaint_form_version_id",
                name="complaints_form_version_id_fkey",
                ondelete="RESTRICT",
            ),
        ),
    )
    op.add_column("complaints", sa.Column("form_answers", postgresql.JSONB()))
    op.create_index("complaints_form_answers", "complaints", ["form_answers"], postgresql_using="gin")


def downgrade() -> None:
    op.drop_index("complaints_form_answers", table_name="complaints")
    op.drop_column("complaints", "form_answers")
    op.drop_column("complaints", "form_version_id")
    op.drop_index("complaint_form_versions_single_published", table_name="complaint_form_versions")
    op.drop_table("complaint_form_versions")
    sa.Enum(name="complaint_form_version_status").drop(op.get_bind(), checkfirst=True)
