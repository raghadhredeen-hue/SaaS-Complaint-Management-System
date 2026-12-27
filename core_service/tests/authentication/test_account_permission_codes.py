"""`AccountPermissionCodes`: an employee's permissions are their role's plus their delegations (FR-07, FR-36)."""

from dataclasses import replace
from uuid import uuid4

import pytest

from core_service.authentication.account_permission_codes import AccountPermissionCodes
from core_service.authentication.account_type import AccountType
from core_service.authentication.permission_catalog import (
    EMPLOYEE_PERMISSION_CODES,
    PermissionCode,
    permission_codes_for,
)
from core_service.tests.in_memory_repositories.in_memory_role_repository import (
    DEFAULT_ROLE_ID,
    InMemoryRoleRepository,
    default_role,
    new_role,
)
from core_service.tests.in_memory_repositories.in_memory_user_account_and_delegation_repositories import user_account

RECORD = PermissionCode.COMPLAINT_STATUS_TRANSITIONS_RECORD
DOCUMENT = PermissionCode.COMPLAINT_RESOLUTION_DOCUMENT
ASSIGN_PRIORITY = PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN
CLOSER = new_role("مغلق الشكاوى", "Closer", RECORD)
VIEWER = new_role("مطّلع", "Viewer")


class DelegatedCodes:
    def __init__(self, codes_by_account=None) -> None:
        self.codes_by_account = codes_by_account or {}

    def delegated_permission_codes_of(self, account_id):
        return frozenset(self.codes_by_account.get(account_id, ()))


def _codes(account, delegated=None) -> frozenset[PermissionCode]:
    roles = InMemoryRoleRepository([default_role(), CLOSER, VIEWER])
    return AccountPermissionCodes(DelegatedCodes(delegated), roles).of(account)


def _employee(role_id):
    return replace(user_account(uuid4(), AccountType.TENANT_EMPLOYEE), role_id=role_id)


@pytest.mark.parametrize(
    ("role_id", "expected"),
    [(DEFAULT_ROLE_ID, EMPLOYEE_PERMISSION_CODES), (CLOSER.role_id, {RECORD}), (VIEWER.role_id, set())],
    ids=["default_role", "closer", "viewer"],
)
def test_an_employee_holds_the_permissions_of_their_role(role_id, expected) -> None:
    assert _codes(_employee(role_id)) == expected


def test_an_employee_keeps_a_delegation_whatever_their_role() -> None:
    employee = _employee(VIEWER.role_id)

    assert _codes(employee, {employee.user_account_id: {ASSIGN_PRIORITY}}) == {ASSIGN_PRIORITY}


def test_an_employee_without_a_role_holds_only_their_delegations() -> None:
    employee = _employee(None)

    assert _codes(employee, {employee.user_account_id: {ASSIGN_PRIORITY}}) == {ASSIGN_PRIORITY}


@pytest.mark.parametrize("account_type", [AccountType.TENANT_ADMIN, AccountType.CUSTOMER])
def test_other_accounts_hold_the_permissions_of_their_type(account_type) -> None:
    assert _codes(user_account(uuid4(), account_type)) == permission_codes_for(account_type)
