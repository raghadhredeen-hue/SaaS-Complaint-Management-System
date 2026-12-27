"""Every permission code of the system (no `permissions` table), and who holds which.

This file is the only place that says what an account may do:
- `PermissionCode`: every code. Each work item adds the codes it needs here.
- `TENANT_ADMIN_ONLY_PERMISSION_CODES`: tenant configuration, assignment and
  delegation. Only a tenant admin account ever holds them; they can never be
  delegated or given by a role.
- `DELEGABLE_PERMISSION_CODES`: held by the tenant admin, who may delegate each
  one to chosen employees of the same tenant (`permission_delegations`).
  Today: setting a complaint's priority level by hand.
- `PERMISSION_CODES_BY_ACCOUNT_TYPE`: what each account type holds before any
  delegation.
- `EMPLOYEE_PERMISSION_CODES`: what a role may contain (FR-07). An employee's
  role narrows the employee set to the role's codes; it can never add a code,
  least of all a tenant-admin-only one. Setting priorities stays a delegation.
"""

from collections.abc import Iterable, Mapping
from enum import StrEnum

from core_service.authentication.account_type import AccountType


class PermissionCode(StrEnum):
    TENANT_PROFILE_MANAGE = "tenant_profile.manage"                                # FR-08
    PRIORITY_LEVELS_MANAGE = "priority_levels.manage"                              # FR-13, FR-36, ADR-016
    DEPARTMENTS_MANAGE = "departments.manage"                                      # FR-05 (+ FR-31)
    COMPLAINT_TYPES_MANAGE = "complaint_types.manage"                              # D17
    AI_ANALYSIS_SETTINGS_MANAGE = "ai_analysis_settings.manage"                    # FR-36
    EMPLOYEE_ACCOUNTS_MANAGE = "employee_accounts.manage"                          # FR-06
    ROLES_MANAGE = "roles.manage"                                                  # FR-07
    PERMISSION_DELEGATIONS_MANAGE = "permission_delegations.manage"                # who may set priorities
    COMPLAINT_ASSIGNMENT_MANAGE = "complaint_assignment.manage"                    # FR-17
    COMPLAINT_DEPARTMENT_ROUTE = "complaint_department.route"                      # FR-14 (department)
    COMPLAINT_PRIORITY_LEVEL_ASSIGN = "complaint_priority_level.assign"            # FR-13, FR-14 (priority)
    COMPLAINT_STATUS_TRANSITIONS_RECORD = "complaint_status_transitions.record"    # FR-16, FR-29
    COMPLAINT_RESOLUTION_DOCUMENT = "complaint_resolution.document"                # FR-19
    COMPLAINT_INTERNAL_COMMENTS_WRITE = "complaint_internal_comments.write"        # FR-18
    COMPLAINT_DUE_DATE_SET = "complaint_due_date.set"                              # FR-34
    COMPLAINT_ESCALATIONS_RAISE = "complaint_escalations.raise"                    # FR-39
    COMPLAINT_FORM_MANAGE = "complaint_form.manage"                                # FR-09
    PERFORMANCE_REPORTS_VIEW = "performance_reports.view"                          # FR-24
    COMPLAINT_EXPORTS_CREATE = "complaint_exports.create"                          # FR-33
    TENANT_BRANDING_MANAGE = "tenant_branding.manage"                              # FR-04
    ORGANIZATION_AUDIT_LOG_VIEW = "organization_audit_log.view"                    # FR-23 (S4-02)


TENANT_ADMIN_ONLY_PERMISSION_CODES: frozenset[PermissionCode] = frozenset({
    PermissionCode.TENANT_PROFILE_MANAGE,
    PermissionCode.PRIORITY_LEVELS_MANAGE,
    PermissionCode.DEPARTMENTS_MANAGE,
    PermissionCode.COMPLAINT_TYPES_MANAGE,
    PermissionCode.AI_ANALYSIS_SETTINGS_MANAGE,
    PermissionCode.EMPLOYEE_ACCOUNTS_MANAGE,
    PermissionCode.ROLES_MANAGE,
    PermissionCode.PERMISSION_DELEGATIONS_MANAGE,
    PermissionCode.COMPLAINT_ASSIGNMENT_MANAGE,
    PermissionCode.COMPLAINT_DEPARTMENT_ROUTE,
    PermissionCode.COMPLAINT_FORM_MANAGE,
    PermissionCode.PERFORMANCE_REPORTS_VIEW,
    PermissionCode.COMPLAINT_EXPORTS_CREATE,
    PermissionCode.TENANT_BRANDING_MANAGE,
    PermissionCode.ORGANIZATION_AUDIT_LOG_VIEW,
})

DELEGABLE_PERMISSION_CODES: frozenset[PermissionCode] = frozenset({
    PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN,
})

EMPLOYEE_PERMISSION_CODES: frozenset[PermissionCode] = frozenset({
    PermissionCode.COMPLAINT_STATUS_TRANSITIONS_RECORD,
    PermissionCode.COMPLAINT_RESOLUTION_DOCUMENT,
    PermissionCode.COMPLAINT_INTERNAL_COMMENTS_WRITE,
    PermissionCode.COMPLAINT_DUE_DATE_SET,
    PermissionCode.COMPLAINT_ESCALATIONS_RAISE,
})

PERMISSION_CODES_BY_ACCOUNT_TYPE: Mapping[AccountType, frozenset[PermissionCode]] = {
    AccountType.TENANT_ADMIN: frozenset(PermissionCode),
    AccountType.TENANT_EMPLOYEE: EMPLOYEE_PERMISSION_CODES,
    AccountType.CUSTOMER: frozenset(),  # a customer acts only on their own complaints (the visibility rule)
}


def permission_codes_for(
    account_type: AccountType,
    delegated_permission_codes: Iterable[PermissionCode] = (),
    role_permission_codes: Iterable[PermissionCode] | None = None,
) -> frozenset[PermissionCode]:
    """The account type's codes, narrowed to an employee's role, plus the delegable codes the tenant admin
    delegated to this employee. `role_permission_codes=None` narrows nothing (an account without a role)."""
    granted = PERMISSION_CODES_BY_ACCOUNT_TYPE[account_type]
    if account_type is AccountType.TENANT_ADMIN:
        return granted
    if account_type is AccountType.TENANT_EMPLOYEE:
        if role_permission_codes is not None:
            granted = granted & frozenset(role_permission_codes)
        granted = granted | (frozenset(delegated_permission_codes) & DELEGABLE_PERMISSION_CODES)
    return granted - TENANT_ADMIN_ONLY_PERMISSION_CODES
