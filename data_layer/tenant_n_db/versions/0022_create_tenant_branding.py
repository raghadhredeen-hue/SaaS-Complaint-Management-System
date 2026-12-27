"""The organization's look (step 18, FR-04): its logo and its main colour.

- `tenant_branding`: exactly one row, created here empty (the platform's look until the tenant admin
  sets one). The logo file itself is in the tenant's file storage, under its id; the row keeps the id
  and the image type. The colour is `#RRGGBB` in capitals.
- `audit_log_action` gets `tenant_branding_revised`, which names no complaint, so the CHECK that keeps
  `complaint_id` required for every complaint action lists it too.

Downgrade: the table is dropped; PostgreSQL cannot remove an enum label, so the audit label stays, and
restoring the CHECK fails while branding revisions are recorded.

Revision ID: 0022
Revises: 0021
"""

import sqlalchemy as sa
from alembic import op

revision = "0022"
down_revision = "0021"
branch_labels = None
depends_on = None

_ORGANIZATION_ACTIONS_BEFORE = "('employee_account_created', 'employee_account_revised', 'tenant_profile_revised')"
_ORGANIZATION_ACTIONS = (
    "('employee_account_created', 'employee_account_revised', 'tenant_branding_revised', 'tenant_profile_revised')"
)


def upgrade() -> None:
    op.create_table(
        "tenant_branding",
        sa.Column("tenant_branding_id", sa.SmallInteger(), primary_key=True),
        sa.Column("logo_id", sa.Uuid()),
        sa.Column("logo_file_type", sa.String(8)),
        sa.Column("brand_color", sa.String(7)),
        sa.Column("revised_at", sa.DateTime(timezone=True)),
        sa.Column(
            "revised_by_account_id",
            sa.Uuid(),
            sa.ForeignKey("user_accounts.user_account_id", name="tenant_branding_revised_by_account_id_fkey", ondelete="RESTRICT"),
        ),
        sa.CheckConstraint("tenant_branding_id = 1", name="tenant_branding_single_row"),
        sa.CheckConstraint("brand_color ~ '^#[0-9A-F]{6}$'", name="tenant_branding_brand_color_format"),
        sa.CheckConstraint("(logo_id IS NULL) = (logo_file_type IS NULL)", name="tenant_branding_logo_has_a_type"),
    )
    op.execute("INSERT INTO tenant_branding (tenant_branding_id) VALUES (1)")
    op.execute("ALTER TYPE audit_log_action ADD VALUE 'tenant_branding_revised'")
    op.drop_constraint("audit_log_entries_complaint_actions_name_a_complaint", "audit_log_entries", type_="check")
    # Compared as text: a new enum label cannot be used as a label in the transaction that adds it.
    op.create_check_constraint(
        "audit_log_entries_complaint_actions_name_a_complaint",
        "audit_log_entries",
        f"complaint_id IS NOT NULL OR audit_log_action::text IN {_ORGANIZATION_ACTIONS}",
    )


def downgrade() -> None:
    op.drop_constraint("audit_log_entries_complaint_actions_name_a_complaint", "audit_log_entries", type_="check")
    op.create_check_constraint(
        "audit_log_entries_complaint_actions_name_a_complaint",
        "audit_log_entries",
        f"complaint_id IS NOT NULL OR audit_log_action::text IN {_ORGANIZATION_ACTIONS_BEFORE}",
    )
    op.drop_table("tenant_branding")
