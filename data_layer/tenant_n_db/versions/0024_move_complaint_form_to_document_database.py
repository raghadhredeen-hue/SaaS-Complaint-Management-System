"""The complaint form leaves the tenant database for the shared Document Database (FR-09).

Its versions and answers now live in MongoDB, one collection pair per tenant
(`tenant_document_collections.py`). This drops what migration 0020 added: the
`complaint_form_versions` table and its status type, and `complaints.form_version_id`
and `complaints.form_answers` with their GIN index.

The data is not lost: `make migrate-all-tenant-databases` copies a tenant's form versions
and answers to the Document Database before it runs this migration
(`complaint_form_document_copy.py`), and stops for a tenant whose copy fails.

Downgrade: the table, the type, the columns and the index come back empty (the data stays in
the Document Database).

Revision ID: 0024
Revises: 0023
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0024"
down_revision = "0023"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_index("complaints_form_answers", table_name="complaints")
    op.drop_column("complaints", "form_answers")
    op.drop_constraint("complaints_form_version_id_fkey", "complaints", type_="foreignkey")
    op.drop_column("complaints", "form_version_id")
    op.drop_index("complaint_form_versions_single_published", table_name="complaint_form_versions")
    op.drop_table("complaint_form_versions")
    sa.Enum(name="complaint_form_version_status").drop(op.get_bind(), checkfirst=True)


def downgrade() -> None:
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
