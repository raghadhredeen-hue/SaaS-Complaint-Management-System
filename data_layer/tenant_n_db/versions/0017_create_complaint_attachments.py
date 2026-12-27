"""The files attached to a complaint (step 8, FR-30).

- `complaint_attachments`: one row per file; the file itself is in the tenant's file storage, under
  `complaints/<complaint id>/<attachment id>`. `file_type` is read from the content when the file is
  attached. `uploaded_by_customer` says who may see the file: the customer sees only these.
- `audit_log_action` gets `complaint_attachment_added` and `complaint_attachment_removed`; both name a
  complaint, so the CHECK on `complaint_id` does not change.

Downgrade: the table and its type are dropped; PostgreSQL cannot remove an enum label, so the two
audit labels stay.

Revision ID: 0017
Revises: 0016
"""

import sqlalchemy as sa
from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TYPE audit_log_action ADD VALUE 'complaint_attachment_added'")
    op.execute("ALTER TYPE audit_log_action ADD VALUE 'complaint_attachment_removed'")
    op.create_table(
        "complaint_attachments",
        sa.Column("complaint_attachment_id", sa.Uuid(), primary_key=True),
        sa.Column(
            "complaint_id", sa.Uuid(), sa.ForeignKey("complaints.complaint_id", ondelete="RESTRICT"), nullable=False
        ),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column(
            "file_type",
            sa.Enum("jpeg", "png", "pdf", "docx", "xlsx", name="complaint_attachment_file_type"),
            nullable=False,
        ),
        sa.Column("size_in_bytes", sa.Integer(), nullable=False),
        sa.Column(
            "uploaded_by_account_id",
            sa.Uuid(),
            sa.ForeignKey("user_accounts.user_account_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("uploaded_by_customer", sa.Boolean(), nullable=False),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("size_in_bytes > 0", name="complaint_attachments_size_is_positive"),
    )
    op.create_index("complaint_attachments_by_complaint", "complaint_attachments", ["complaint_id", "uploaded_at"])


def downgrade() -> None:
    op.drop_index("complaint_attachments_by_complaint", table_name="complaint_attachments")
    op.drop_table("complaint_attachments")
    sa.Enum(name="complaint_attachment_file_type").drop(op.get_bind(), checkfirst=True)
