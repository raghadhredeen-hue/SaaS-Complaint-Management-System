"""Deactivating and reactivating an employee (FR-06) and the reopened complaint of an inactive employee.

- `audit_log_action` gets `employee_account_deactivated` and `employee_account_reactivated`, which name no
  complaint, so the CHECK that keeps `complaint_id` required for every complaint action lists them too.
- It also gets `complaint_unassigned`: a closed complaint reopened while its employee is inactive loses its
  assignment, and that names the complaint.

Downgrade: PostgreSQL cannot remove an enum label, so the three labels stay; restoring the CHECK fails while
deactivations or reactivations are recorded.

Revision ID: 0027
Revises: 0026
"""

from alembic import op

revision = "0027"
down_revision = "0026"
branch_labels = None
depends_on = None

_ORGANIZATION_ACTIONS_BEFORE = (
    "('employee_account_created', 'employee_account_revised', 'tenant_branding_revised', 'tenant_profile_revised')"
)
_ORGANIZATION_ACTIONS = (
    "('employee_account_created', 'employee_account_deactivated', 'employee_account_reactivated', "
    "'employee_account_revised', 'tenant_branding_revised', 'tenant_profile_revised')"
)


def upgrade() -> None:
    op.execute("ALTER TYPE audit_log_action ADD VALUE 'employee_account_deactivated'")
    op.execute("ALTER TYPE audit_log_action ADD VALUE 'employee_account_reactivated'")
    op.execute("ALTER TYPE audit_log_action ADD VALUE 'complaint_unassigned'")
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
