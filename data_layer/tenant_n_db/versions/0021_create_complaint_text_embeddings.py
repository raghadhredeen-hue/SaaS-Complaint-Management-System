"""The text embedding of each complaint, for similar complaints (step 15, FR-35, ADR-012).

- The pgvector extension (`vector`) in the tenant's database: the embeddings stay in it, so a
  tenant's complaints never leave its database (ADR-001, ADR-012). Needs pgvector installed on
  the PostgreSQL server (the `pgvector/pgvector:pg16` image of CI has it).
- `complaint_text_embeddings`: one row per complaint, the embedding sent by the AI Microservice
  and the name of the encoder that computed it. The column has no fixed dimension: only
  embeddings of the same encoder are compared, so changing the encoder needs no migration.
  The search is exact (no approximate index), which fits a tenant's number of complaints.

Downgrade: the table is dropped; the extension stays, as another object may use it.

Revision ID: 0021
Revises: 0020
"""

import sqlalchemy as sa
from alembic import op

revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None


class _Vector(sa.types.UserDefinedType):
    """pgvector's `vector`, without a dimension (the migration keeps its own literal type, like its other values)."""

    cache_ok = True

    def get_col_spec(self, **_kw) -> str:
        return "vector"


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table(
        "complaint_text_embeddings",
        sa.Column(
            "complaint_id", sa.Uuid(), sa.ForeignKey("complaints.complaint_id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("embedding_encoder_name", sa.String(200), nullable=False),
        sa.Column("complaint_text_embedding", _Vector(), nullable=False),
        sa.Column("computed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("complaint_text_embeddings")
