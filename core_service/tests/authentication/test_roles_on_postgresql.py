"""Roles on PostgreSQL (FR-07; TEST_POSTGRESQL_ADMIN_URL, skipped otherwise).

- Every tenant starts with one default role «موظف» / "Employee" holding both employee permissions
  (migration 0015), and only one role can be the default.
- A role is saved with its permissions, read back with its number of employees, and deleted with them.
- The database itself keeps every employee with a role, other accounts without one, and refuses to
  delete a role that an employee has, even past the use case.
"""

from dataclasses import replace
from uuid import uuid4

import pytest

pytestmark = pytest.mark.requires_tenant_database

RECORD = "complaint_status_transitions.record"
DOCUMENT = "complaint_resolution.document"


def _roles(session):
    from core_service.repositories.authentication.role_repository import SqlAlchemyRoleRepository

    return SqlAlchemyRoleRepository(session)


def test_every_tenant_starts_with_the_default_role_holding_both_employee_permissions(tenant_database_session) -> None:
    from core_service.authentication.permission_catalog import EMPLOYEE_PERMISSION_CODES

    [item] = _roles(tenant_database_session).list_roles_with_employee_counts()

    assert (item.role.name_ar, item.role.name_en, item.role.is_default, item.employee_count) == ("موظف", "Employee", True, 0)
    assert item.role.permission_codes == EMPLOYEE_PERMISSION_CODES


def test_a_role_is_saved_with_its_permissions_counted_and_deleted_with_them(tenant_database_session) -> None:
    from sqlalchemy import text

    from core_service.authentication.account_type import AccountType
    from core_service.authentication.permission_catalog import PermissionCode
    from core_service.authentication.roles_and_permissions.role import Role
    from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account

    session = tenant_database_session
    roles = _roles(session)
    closer = Role(uuid4(), "مغلق الشكاوى", "Closer", frozenset({PermissionCode.COMPLAINT_STATUS_TRANSITIONS_RECORD}))
    roles.save_role(closer)
    roles.save_role(replace(closer, permission_codes=frozenset({PermissionCode.COMPLAINT_RESOLUTION_DOCUMENT})))
    employee = add_test_account(session, AccountType.TENANT_EMPLOYEE, "موظف")
    accounts = SqlAlchemyUserAccountRepository(session)
    accounts.save_employee_account(replace(employee, role_id=closer.role_id))

    listed = roles.list_roles_with_employee_counts()
    assert [(item.role.name_en, item.employee_count) for item in listed] == [("Employee", 0), ("Closer", 1)]
    assert roles.find_role(closer.role_id).permission_codes == {PermissionCode.COMPLAINT_RESOLUTION_DOCUMENT}
    assert roles.permission_codes_of_role(closer.role_id) == {PermissionCode.COMPLAINT_RESOLUTION_DOCUMENT}

    accounts.save_employee_account(replace(employee, role_id=roles.find_default_role().role_id))
    roles.delete_role(closer.role_id)

    assert roles.find_role(closer.role_id) is None
    assert session.execute(text("SELECT count(*) FROM role_permissions WHERE role_id = :id"), {"id": closer.role_id}).scalar() == 0


def test_the_database_refuses_to_delete_a_role_an_employee_has(tenant_database_session) -> None:
    from core_service.authentication.account_type import AccountType
    from core_service.authentication.authentication_domain_errors import RoleHasEmployees
    from core_service.authentication.roles_and_permissions.role import Role
    from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account

    session = tenant_database_session
    roles = _roles(session)
    closer = Role(uuid4(), "مغلق الشكاوى", "Closer", frozenset())
    roles.save_role(closer)
    employee = add_test_account(session, AccountType.TENANT_EMPLOYEE)
    SqlAlchemyUserAccountRepository(session).save_employee_account(replace(employee, role_id=closer.role_id))

    with pytest.raises(RoleHasEmployees) as refused:
        roles.delete_role(closer.role_id)  # straight to the repository: the foreign key decides

    assert refused.value.details == {"employee_count": 1}
    assert roles.find_role(closer.role_id) == closer  # the transaction is still usable


@pytest.mark.parametrize(
    ("account_type", "with_role"),
    [("tenant_employee", False), ("tenant_admin", True), ("customer", True)],
    ids=["employee_without_role", "admin_with_role", "customer_with_role"],
)
def test_every_employee_has_a_role_and_no_other_account_has_one(tenant_database_session, account_type, with_role) -> None:
    from sqlalchemy import text
    from sqlalchemy.exc import IntegrityError

    session = tenant_database_session
    default_role_id = _roles(session).find_default_role().role_id

    with pytest.raises(IntegrityError, match="user_accounts_employee_has_role"), session.begin_nested():
        session.execute(
            text("INSERT INTO user_accounts (user_account_id, email, password_hash, display_name, account_type, "
                 "preferred_language, role_id) VALUES (:id, :email, 'hash', 'x', :type, 'ar', :role_id)"),
            {"id": uuid4(), "email": f"{uuid4().hex}@example.test", "type": account_type,
             "role_id": default_role_id if with_role else None},
        )


def test_only_one_role_can_be_the_default(tenant_database_session) -> None:
    from sqlalchemy import text
    from sqlalchemy.exc import IntegrityError

    with pytest.raises(IntegrityError, match="roles_single_default"), tenant_database_session.begin_nested():
        tenant_database_session.execute(
            text("INSERT INTO roles (role_id, name_ar, name_en, is_default) VALUES (:id, 'آخر', 'Other', true)"),
            {"id": uuid4()},
        )


def test_the_migration_gives_existing_employees_the_default_role(postgresql_test_cluster) -> None:
    """An employee created before 0015 gets «موظف» with both permissions, an admin stays without a role."""
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine, text

    from core_service.tenant_setup.tenant_schema_migration_runner import TENANT_MIGRATIONS_DIRECTORY

    database_url = postgresql_test_cluster.create_database(f"test_tenant_0014_{uuid4().hex[:8]}")
    config = Config()
    config.set_main_option("script_location", str(TENANT_MIGRATIONS_DIRECTORY))
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    command.upgrade(config, "0014")
    engine = create_engine(database_url)
    try:
        with engine.begin() as connection:
            for account_type in ("tenant_employee", "tenant_admin"):
                connection.execute(
                    text("INSERT INTO user_accounts (user_account_id, email, password_hash, display_name, account_type, "
                         "preferred_language) VALUES (:id, :email, 'hash', 'x', :type, 'ar')"),
                    {"id": uuid4(), "email": f"{account_type}@example.test", "type": account_type},
                )
        command.upgrade(config, "0015")
        with engine.connect() as connection:
            rows = connection.execute(text(
                "SELECT a.account_type::text, r.name_en, r.is_default, "
                "array(SELECT permission_code FROM role_permissions p WHERE p.role_id = r.role_id ORDER BY 1) "
                "FROM user_accounts a LEFT JOIN roles r ON r.role_id = a.role_id ORDER BY 1"
            )).all()
    finally:
        engine.dispose()

    assert [tuple(row) for row in rows] == [
        ("tenant_admin", None, None, []),
        ("tenant_employee", "Employee", True, [DOCUMENT, RECORD]),
    ]


def test_an_employee_s_permissions_follow_their_role_on_every_request(tenant_database_session) -> None:
    from core_service.authentication.account_permission_codes import AccountPermissionCodes
    from core_service.authentication.account_type import AccountType
    from core_service.authentication.permission_catalog import EMPLOYEE_PERMISSION_CODES, PermissionCode
    from core_service.repositories.authentication.permission_delegation_repository import (
        SqlAlchemyPermissionDelegationRepository,
    )
    from core_service.authentication.roles_and_permissions.role import Role
    from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account

    session = tenant_database_session
    roles = _roles(session)
    closer = Role(uuid4(), "مغلق الشكاوى", "Closer", frozenset({PermissionCode.COMPLAINT_STATUS_TRANSITIONS_RECORD}))
    roles.save_role(closer)
    employee = add_test_account(session, AccountType.TENANT_EMPLOYEE)
    accounts = SqlAlchemyUserAccountRepository(session)
    permission_codes = AccountPermissionCodes(SqlAlchemyPermissionDelegationRepository(session), roles)

    before = permission_codes.of(accounts.find_active_user_account(employee.user_account_id))
    accounts.save_employee_account(replace(employee, role_id=closer.role_id))
    after = permission_codes.of(accounts.find_active_user_account(employee.user_account_id))

    assert before == EMPLOYEE_PERMISSION_CODES
    assert after == {PermissionCode.COMPLAINT_STATUS_TRANSITIONS_RECORD}
