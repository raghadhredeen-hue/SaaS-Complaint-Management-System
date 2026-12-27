"""One audit log entry (FR-23), independent of any database.

The audit log records what happened to a complaint, except its status
transitions: those are already recorded, append-only, in
`complaint_status_transitions` (ADR-015). It also records the tenant admin's
revisions of the organization's profile (FR-08) and of its look (FR-04), and the employee accounts the
tenant admin creates and edits (FR-06); those entries name no complaint. The files
attached to a complaint and removed from it are recorded on the complaint (FR-30). The SQLAlchemy mapping is `AuditLogEntryRow`; only the repository
converts between the two.

`action_details` holds the values of one action, under the same names as the
complaint's columns (`department_id`, `priority_assignment_state`...).
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class AuditLogAction(StrEnum):
    COMPLAINT_ASSIGNED_TO_EMPLOYEE = "complaint_assigned_to_employee"        # FR-17
    COMPLAINT_ROUTED_TO_DEPARTMENT = "complaint_routed_to_department"        # FR-12, FR-14
    COMPLAINT_PRIORITY_LEVEL_ASSIGNED = "complaint_priority_level_assigned"  # FR-13, FR-14
    TENANT_PROFILE_REVISED = "tenant_profile_revised"                        # FR-08: names no complaint
    EMPLOYEE_ACCOUNT_CREATED = "employee_account_created"                    # FR-06: names no complaint
    EMPLOYEE_ACCOUNT_REVISED = "employee_account_revised"                    # FR-06: names no complaint
    COMPLAINT_ATTACHMENT_ADDED = "complaint_attachment_added"                # FR-30
    COMPLAINT_ATTACHMENT_REMOVED = "complaint_attachment_removed"            # FR-30
    INTERNAL_COMMENT_POSTED = "internal_comment_posted"                      # FR-18
    INTERNAL_COMMENT_REVISED = "internal_comment_revised"                    # FR-18: keeps the text before
    INTERNAL_COMMENT_DELETED = "internal_comment_deleted"                    # FR-18: keeps the deleted text
    COMPLAINT_DUE_DATE_SET = "complaint_due_date_set"                        # FR-34: by a person or from the priority
    COMPLAINT_ESCALATED = "complaint_escalated"                              # FR-39
    RESOLUTION_RATED = "resolution_rated"                                    # FR-32: by the customer
    TENANT_BRANDING_REVISED = "tenant_branding_revised"                      # FR-04: names no complaint
    EMPLOYEE_ACCOUNT_DEACTIVATED = "employee_account_deactivated"            # FR-06: names no complaint
    EMPLOYEE_ACCOUNT_REACTIVATED = "employee_account_reactivated"            # FR-06: names no complaint
    COMPLAINT_UNASSIGNED = "complaint_unassigned"                            # FR-06: reopened, its employee inactive


ORGANIZATION_AUDIT_LOG_ACTIONS = frozenset({
    AuditLogAction.TENANT_PROFILE_REVISED,
    AuditLogAction.EMPLOYEE_ACCOUNT_CREATED,
    AuditLogAction.EMPLOYEE_ACCOUNT_REVISED,
    AuditLogAction.TENANT_BRANDING_REVISED,
    AuditLogAction.EMPLOYEE_ACCOUNT_DEACTIVATED,
    AuditLogAction.EMPLOYEE_ACCOUNT_REACTIVATED,
})
"""The actions that name no complaint. Every other action names one (a database CHECK says the same)."""


@dataclass(frozen=True, slots=True)
class AuditLogEntry:
    audit_log_entry_id: UUID
    complaint_id: UUID | None  # None only for `ORGANIZATION_AUDIT_LOG_ACTIONS`
    audit_log_action: AuditLogAction
    performed_by_account_id: UUID | None  # None: the system (the AI result or the overdue analysis recovery)
    performed_at: datetime
    action_details: Mapping[str, str | None]


NAMED_ACCOUNT_DETAIL_KEYS = ("assigned_employee_account_id", "employee_account_id", "previous_employee_account_id")
"""The details that name an account (the employee assigned, created, revised, deactivated or unassigned): the screen shows its name."""


def named_account_id_of(entry: AuditLogEntry) -> UUID | None:
    for key in NAMED_ACCOUNT_DETAIL_KEYS:
        if entry.action_details.get(key):
            return UUID(str(entry.action_details[key]))
    return None
