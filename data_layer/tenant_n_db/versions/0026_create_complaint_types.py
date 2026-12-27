"""Create complaint_types and link complaints to them (D17: the priority by complaint type).

- `complaint_types`: each type of the tenant sits in one department and carries one priority
  level; it is never deleted, only deactivated (`is_active`). Two active types of the same
  department cannot share a name in a language (case-insensitive unique indexes, as departments).
- `complaints.complaint_type_id`: the type the customer chose when submitting, NULL when they
  chose none (and for every complaint submitted before this migration).

Downgrade: the column, then the table, are dropped.

Revision ID: 0026
Revises: 0025
"""

import sqlalchemy as sa
from alembic import op

revision = "0026"
down_revision = "0025"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "complaint_types",
        sa.Column("complaint_type_id", sa.Uuid(), primary_key=True),
        sa.Column(
            "department_id", sa.Uuid(),
            sa.ForeignKey("departments.department_id", name="complaint_types_department_id_fkey", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("name_ar", sa.String(80), nullable=False),
        sa.Column("name_en", sa.String(80), nullable=False),
        sa.Column(
            "priority_level_id", sa.Uuid(),
            sa.ForeignKey(
                "priority_levels.priority_level_id", name="complaint_types_priority_level_id_fkey", ondelete="RESTRICT"
            ),
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    # Backs ComplaintTypeEditor's rule "two active types of one department cannot share a name" when two requests race.
    for column in ("name_ar", "name_en"):
        op.create_index(
            f"complaint_types_active_{column}_unique", "complaint_types", ["department_id", sa.text(f"lower({column})")],
            unique=True, postgresql_where=sa.text("is_active"),
        )
    op.add_column(
        "complaints",
        sa.Column(
            "complaint_type_id", sa.Uuid(),
            sa.ForeignKey("complaint_types.complaint_type_id", name="complaints_complaint_type_id_fkey", ondelete="RESTRICT"),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_constraint("complaints_complaint_type_id_fkey", "complaints", type_="foreignkey")
    op.drop_column("complaints", "complaint_type_id")
    op.drop_table("complaint_types")
