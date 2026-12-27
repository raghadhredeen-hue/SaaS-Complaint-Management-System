"""`RoleManagement`: the tenant admin defines roles among the employee's permissions (FR-07).

- A role holds only the employee's own permissions; it may hold none.
- Names are unique in each language, without case or extra spaces.
- The default role «موظف» cannot be deleted, nor a role that employees still have.
"""

from dataclasses import replace
from uuid import uuid4

import pytest

from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_domain_errors import (
    DefaultRoleCannotBeDeleted,
    RoleHasEmployees,
    RoleNameTaken,
    RoleNotFound,
    RolePermissionCodeNotAssignable,
)
from core_service.authentication.permission_catalog import (
    DELEGABLE_PERMISSION_CODES,
    TENANT_ADMIN_ONLY_PERMISSION_CODES,
    PermissionCode,
)
from core_service.authentication.roles_and_permissions.role import Role
from core_service.authentication.roles_and_permissions.role_management import RoleManagement
from core_service.tests.in_memory_repositories.in_memory_role_repository import DEFAULT_ROLE_ID, InMemoryRoleRepository
from core_service.tests.in_memory_repositories.in_memory_user_account_and_delegation_repositories import (
    InMemoryUserAccountRepository,
    user_account,
)

RECORD = PermissionCode.COMPLAINT_STATUS_TRANSITIONS_RECORD
DOCUMENT = PermissionCode.COMPLAINT_RESOLUTION_DOCUMENT


@pytest.fixture
def accounts() -> InMemoryUserAccountRepository:
    return InMemoryUserAccountRepository()


@pytest.fixture
def roles(accounts) -> InMemoryRoleRepository:
    return InMemoryRoleRepository(user_account_repository=accounts)


@pytest.fixture
def management(roles) -> RoleManagement:
    return RoleManagement(roles)


def _employee_with_role(accounts: InMemoryUserAccountRepository, role: Role) -> None:
    employee = replace(user_account(uuid4(), AccountType.TENANT_EMPLOYEE), role_id=role.role_id)
    accounts.accounts[employee.user_account_id] = employee


def test_a_defined_role_holds_the_chosen_employee_permissions_with_cleaned_names(management, roles) -> None:
    closer = management.define_role(name_ar="  مغلق   الشكاوى ", name_en=" Closer ", permission_codes=[RECORD])

    assert (closer.name_ar, closer.name_en, closer.permission_codes, closer.is_default) == (
        "مغلق الشكاوى", "Closer", {RECORD}, False
    )
    assert roles.roles[closer.role_id] == closer


def test_a_role_may_hold_no_permission(management) -> None:
    viewer = management.define_role(name_ar="مطّلع", name_en="Viewer", permission_codes=[])

    assert viewer.permission_codes == frozenset()


@pytest.mark.parametrize(
    "refused_code", sorted(TENANT_ADMIN_ONLY_PERMISSION_CODES | DELEGABLE_PERMISSION_CODES)
)
def test_a_role_cannot_hold_a_permission_outside_the_employee_s(management, roles, refused_code) -> None:
    with pytest.raises(RolePermissionCodeNotAssignable) as refused:
        management.define_role(name_ar="دور", name_en="Role", permission_codes=[RECORD, refused_code])

    assert refused.value.details == {"permission_code": str(refused_code)}
    assert list(roles.roles) == [DEFAULT_ROLE_ID]


@pytest.mark.parametrize(("name_ar", "name_en", "language"), [("موظف", "Other", "ar"), ("آخر", "  EMPLOYEE ", "en")])
def test_two_roles_cannot_share_a_name(management, name_ar, name_en, language) -> None:
    with pytest.raises(RoleNameTaken) as refused:
        management.define_role(name_ar=name_ar, name_en=name_en, permission_codes=[])

    assert refused.value.details == {"language": language}


def test_a_revision_changes_names_and_permissions_and_keeps_its_own_name_free(management, roles) -> None:
    closer = management.define_role(name_ar="مغلق الشكاوى", name_en="Closer", permission_codes=[RECORD])

    revised = management.revise_role(closer.role_id, {"name_en": "closer", "permission_codes": frozenset({RECORD, DOCUMENT})})

    assert (revised.name_ar, revised.name_en, revised.permission_codes) == ("مغلق الشكاوى", "closer", {RECORD, DOCUMENT})
    assert roles.roles[closer.role_id] == revised


def test_the_default_role_can_be_renamed_and_narrowed_but_stays_the_default(management) -> None:
    revised = management.revise_role(DEFAULT_ROLE_ID, {"name_en": "Staff", "permission_codes": frozenset({DOCUMENT})})

    assert (revised.name_en, revised.permission_codes, revised.is_default) == ("Staff", {DOCUMENT}, True)


def test_a_revision_to_another_role_s_name_is_refused(management) -> None:
    closer = management.define_role(name_ar="مغلق الشكاوى", name_en="Closer", permission_codes=[RECORD])

    with pytest.raises(RoleNameTaken):
        management.revise_role(closer.role_id, {"name_ar": "موظف"})


def test_an_unknown_role_is_not_found(management) -> None:
    with pytest.raises(RoleNotFound):
        management.revise_role(uuid4(), {"name_en": "Ghost"})
    with pytest.raises(RoleNotFound):
        management.delete_role(uuid4())


def test_a_role_without_employees_is_deleted(management, roles) -> None:
    closer = management.define_role(name_ar="مغلق الشكاوى", name_en="Closer", permission_codes=[RECORD])

    management.delete_role(closer.role_id)

    assert roles.deleted_role_ids == [closer.role_id] and closer.role_id not in roles.roles


def test_the_default_role_cannot_be_deleted(management, roles) -> None:
    with pytest.raises(DefaultRoleCannotBeDeleted):
        management.delete_role(DEFAULT_ROLE_ID)

    assert roles.deleted_role_ids == []


def test_a_role_that_employees_have_cannot_be_deleted_until_they_are_moved(management, roles, accounts) -> None:
    closer = management.define_role(name_ar="مغلق الشكاوى", name_en="Closer", permission_codes=[RECORD])
    _employee_with_role(accounts, closer)
    _employee_with_role(accounts, closer)

    with pytest.raises(RoleHasEmployees) as refused:
        management.delete_role(closer.role_id)

    assert refused.value.details == {"employee_count": 2}
    assert closer.role_id in roles.roles
