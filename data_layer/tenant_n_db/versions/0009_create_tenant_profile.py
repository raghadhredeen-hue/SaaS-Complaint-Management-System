"""Create tenant_profile (FR-08) and let the audit log record the tenant admin's profile revisions.

`tenant_profile` has exactly one row, created here with every field empty, so it
exists in every tenant database, old or new. Provisioning then fills in the
registered name of a new tenant.

`audit_log_entries` gets the action `tenant_profile_revised`, which names no
complaint: `complaint_id` becomes nullable, and a CHECK keeps it required for
every complaint action.

Downgrade: PostgreSQL cannot remove an enum label, so `tenant_profile_revised`
stays in the type; restoring NOT NULL fails while profile revisions are recorded.

Revision ID: 0009
Revises: 0008
"""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None

# The literal values of this migration (the code reads its own definitions; a test compares both).
MAXIMUM_ORGANIZATION_NAME_LENGTH = 120
MAXIMUM_CONTACT_EMAIL_LENGTH = 320
MAXIMUM_CONTACT_PHONE_NUMBER_LENGTH = 30
MAXIMUM_POSTAL_ADDRESS_LENGTH = 300
MAXIMUM_WORKING_HOURS_LENGTH = 200


def upgrade() -> None:
    op.create_table(
        "tenant_profile",
        sa.Column("tenant_profile_id", sa.SmallInteger(), primary_key=True),
        sa.Column("organization_name_ar", sa.String(MAXIMUM_ORGANIZATION_NAME_LENGTH), nullable=True),
        sa.Column("organization_name_en", sa.String(MAXIMUM_ORGANIZATION_NAME_LENGTH), nullable=True),
        sa.Column("contact_email", sa.String(MAXIMUM_CONTACT_EMAIL_LENGTH), nullable=True),
        sa.Column("contact_phone_number", sa.String(MAXIMUM_CONTACT_PHONE_NUMBER_LENGTH), nullable=True),
        sa.Column("postal_address", sa.String(MAXIMUM_POSTAL_ADDRESS_LENGTH), nullable=True),
        sa.Column("working_hours", sa.String(MAXIMUM_WORKING_HOURS_LENGTH), nullable=True),
        sa.Column("revised_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "revised_by_account_id",
            sa.Uuid(),
            sa.ForeignKey("user_accounts.user_account_id",
                          name="tenant_profile_revised_by_account_id_fkey", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.CheckConstraint("tenant_profile_id = 1", name="tenant_profile_single_row"),
    )
    op.execute("INSERT INTO tenant_profile (tenant_profile_id) VALUES (1)")

    op.execute("ALTER TYPE audit_log_action ADD VALUE 'tenant_profile_revised'")
    op.alter_column("audit_log_entries", "complaint_id", nullable=True)
    # Compared as text: a new enum label cannot be used as a label in the transaction that adds it.
    op.create_check_constraint(
        "audit_log_entries_complaint_actions_name_a_complaint",
        "audit_log_entries",
        "complaint_id IS NOT NULL OR audit_log_action::text IN ('tenant_profile_revised')",
    )


def downgrade() -> None:
    op.drop_constraint("audit_log_entries_complaint_actions_name_a_complaint", "audit_log_entries", type_="check")
    op.alter_column("audit_log_entries", "complaint_id", nullable=False)
    op.drop_table("tenant_profile")
