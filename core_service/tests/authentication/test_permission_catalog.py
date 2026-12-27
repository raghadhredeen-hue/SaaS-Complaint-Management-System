"""Who may do what (FR-07): tenant configuration, assignment and delegation stay with the tenant admin;
setting priorities is the tenant admin's, and they may delegate it to chosen employees."""

import pytest

from core_service.authentication.account_type import AccountType
from core_service.authentication.permission_catalog import (
    DELEGABLE_PERMISSION_CODES,
    EMPLOYEE_PERMISSION_CODES,
    TENANT_ADMIN_ONLY_PERMISSION_CODES,
    PermissionCode,
    permission_codes_for,
)


def test_the_tenant_admin_holds_every_permission() -> None:
    assert permission_codes_for(AccountType.TENANT_ADMIN) == frozenset(PermissionCode)


@pytest.mark.parametrize("account_type", [AccountType.TENANT_EMPLOYEE, AccountType.CUSTOMER])
def test_no_other_account_type_holds_a_tenant_configuration_permission(account_type) -> None:
    assert not permission_codes_for(account_type) & TENANT_ADMIN_ONLY_PERMISSION_CODES


def test_tenant_admin_only_codes_are_configuration_assignment_department_routing_and_delegation() -> None:
    assert TENANT_ADMIN_ONLY_PERMISSION_CODES == {
        PermissionCode.TENANT_PROFILE_MANAGE,
        PermissionCode.DEPARTMENTS_MANAGE,
        PermissionCode.COMPLAINT_TYPES_MANAGE,  # D17
        PermissionCode.PRIORITY_LEVELS_MANAGE,
        PermissionCode.AI_ANALYSIS_SETTINGS_MANAGE,
        PermissionCode.EMPLOYEE_ACCOUNTS_MANAGE,
        PermissionCode.ROLES_MANAGE,
        PermissionCode.PERMISSION_DELEGATIONS_MANAGE,
        PermissionCode.COMPLAINT_ASSIGNMENT_MANAGE,
        PermissionCode.COMPLAINT_DEPARTMENT_ROUTE,
        PermissionCode.COMPLAINT_FORM_MANAGE,
        PermissionCode.PERFORMANCE_REPORTS_VIEW,  # FR-24
        PermissionCode.COMPLAINT_EXPORTS_CREATE,  # FR-33
        PermissionCode.TENANT_BRANDING_MANAGE,  # FR-04
        PermissionCode.ORGANIZATION_AUDIT_LOG_VIEW,  # FR-23 (S4-02)
    }


def test_an_employee_handles_the_complaints_assigned_to_them_but_does_not_set_priorities() -> None:
    assert permission_codes_for(AccountType.TENANT_EMPLOYEE) == {
        PermissionCode.COMPLAINT_STATUS_TRANSITIONS_RECORD,
        PermissionCode.COMPLAINT_RESOLUTION_DOCUMENT,
        PermissionCode.COMPLAINT_INTERNAL_COMMENTS_WRITE,  # FR-18
        PermissionCode.COMPLAINT_DUE_DATE_SET,  # FR-34
        PermissionCode.COMPLAINT_ESCALATIONS_RAISE,  # FR-39
    }


def test_setting_priorities_is_the_only_delegable_permission_and_never_a_tenant_admin_only_one() -> None:
    assert DELEGABLE_PERMISSION_CODES == {PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN}
    assert not DELEGABLE_PERMISSION_CODES & TENANT_ADMIN_ONLY_PERMISSION_CODES


def test_a_delegated_employee_also_sets_priorities() -> None:
    codes = permission_codes_for(AccountType.TENANT_EMPLOYEE, {PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN})

    assert PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN in codes


@pytest.mark.parametrize("stored_code", sorted(TENANT_ADMIN_ONLY_PERMISSION_CODES))
def test_a_stored_delegation_of_a_tenant_admin_only_code_gives_nothing(stored_code) -> None:
    assert stored_code not in permission_codes_for(AccountType.TENANT_EMPLOYEE, {stored_code})


def test_a_customer_holds_no_permission_code_even_with_a_stored_delegation() -> None:
    assert permission_codes_for(AccountType.CUSTOMER, {PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN}) == frozenset()


def test_a_role_chooses_among_the_employee_permissions() -> None:
    assert EMPLOYEE_PERMISSION_CODES == permission_codes_for(AccountType.TENANT_EMPLOYEE)


@pytest.mark.parametrize(
    "role_codes",
    [set(), {PermissionCode.COMPLAINT_STATUS_TRANSITIONS_RECORD}, set(EMPLOYEE_PERMISSION_CODES)],
    ids=["no_permission", "status_transitions_only", "both"],
)
def test_an_employee_holds_only_the_permissions_of_their_role(role_codes) -> None:
    assert permission_codes_for(AccountType.TENANT_EMPLOYEE, role_permission_codes=role_codes) == role_codes


def test_a_role_never_gives_more_than_the_employee_permissions() -> None:
    codes = permission_codes_for(
        AccountType.TENANT_EMPLOYEE,
        role_permission_codes={PermissionCode.DEPARTMENTS_MANAGE, PermissionCode.COMPLAINT_RESOLUTION_DOCUMENT},
    )

    assert codes == {PermissionCode.COMPLAINT_RESOLUTION_DOCUMENT}


def test_a_delegation_is_kept_whatever_the_role() -> None:
    codes = permission_codes_for(
        AccountType.TENANT_EMPLOYEE, {PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN}, role_permission_codes=set()
    )

    assert codes == {PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN}
