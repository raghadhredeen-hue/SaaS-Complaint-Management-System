"""Employee accounts on PostgreSQL (FR-06; TEST_POSTGRESQL_ADMIN_URL, skipped otherwise).

With the same reactions as a request (audit log, email outbox):
- a new employee, their audit entry (no complaint, no link) and their "set your password" email are
  saved together, in the transaction of the creation;
- an edit is saved with its audit entry;
- only an employee account is locked for editing.
"""

from uuid import uuid4

import pytest

pytestmark = pytest.mark.requires_tenant_database


def _management_of_a_real_unit_of_work(session):
    from message_broker import DisabledIntegrationEventPublisher

    from core_service.application_factory import domain_event_subscriptions_factory
    from core_service.application_settings import ApplicationSettings
    from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
    from core_service.authentication.password_reset_token_issuance import PasswordResetTokenIssuance
    from core_service.authentication.user_accounts.employee_account_management import (
        EMPLOYEE_INVITATION_LINK_LIFETIME,
        EmployeeAccountManagement,
    )
    from core_service.repositories.authentication.role_repository import SqlAlchemyRoleRepository
    from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
    from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
    from core_service.repositories.tenant_setup.department_repository import SqlAlchemyDepartmentRepository

    settings = ApplicationSettings("unused", "unused/{database_name}", "unused-signing-key-of-32-characters!")
    tenant = ResolvedTenant(uuid4(), "test-tenant", "unused", "Name in the directory")
    dispatcher = DomainEventDispatcher(domain_event_subscriptions_factory(settings, DisabledIntegrationEventPublisher())(session, tenant))
    accounts = SqlAlchemyUserAccountRepository(session)
    management = EmployeeAccountManagement(
        accounts, accounts, accounts, SqlAlchemyDepartmentRepository(session), SqlAlchemyRoleRepository(session),
        PasswordResetTokenIssuance(settings.access_token_signing_key, EMPLOYEE_INVITATION_LINK_LIFETIME),
        dispatcher, lambda token: settings.employee_set_password_url(tenant.tenant_slug, token),
    )
    return management, tenant


def _add_department(session, name_en: str):
    from core_service.tenant_setup.department import Department
    from core_service.repositories.tenant_setup.department_repository import SqlAlchemyDepartmentRepository

    department = Department(uuid4(), name_en, name_en, "", True)
    SqlAlchemyDepartmentRepository(session).save_department(department)
    return department


def _default_role_id(session):
    from core_service.repositories.authentication.role_repository import SqlAlchemyRoleRepository

    return SqlAlchemyRoleRepository(session).find_default_role().role_id


def _employee_audit_entries(session):
    from sqlalchemy import text

    return session.execute(
        text("SELECT audit_log_action::text, complaint_id, performed_by_account_id, action_details FROM audit_log_entries "
             "WHERE audit_log_action::text LIKE 'employee_account_%' ORDER BY performed_at")
    ).all()


def test_the_employee_their_audit_entry_and_their_email_are_saved_together(tenant_database_session) -> None:
    from sqlalchemy import text

    from core_service.authentication.account_type import AccountType
    from core_service.authentication.user_accounts.employee_account_management import EmployeeAccountForm
    from core_service.authentication.user_accounts.user_account import InterfaceLanguage
    from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account

    session = tenant_database_session
    admin = add_test_account(session, AccountType.TENANT_ADMIN, "مدير")
    billing = _add_department(session, "Billing")
    session.commit()
    management, tenant = _management_of_a_real_unit_of_work(session)

    created = management.create_employee_account(
        EmployeeAccountForm("سارة", "Sara@Example.test", billing.department_id, _default_role_id(session), InterfaceLanguage.ENGLISH),
        admin.user_account_id, tenant.tenant_id,
    )
    session.commit()

    [listed] = SqlAlchemyUserAccountRepository(session).list_active_employee_accounts()
    assert (listed.user_account_id, listed.email, listed.department_id, listed.role_id) == (
        created.user_account_id, "Sara@Example.test", billing.department_id, _default_role_id(session)
    )
    [(action, complaint_id, performed_by, details)] = _employee_audit_entries(session)
    assert (action, complaint_id, performed_by) == ("employee_account_created", None, admin.user_account_id)
    assert details == {"employee_account_id": str(created.user_account_id), "email": "Sara@Example.test",
                       "display_name": "سارة", "department_id": str(billing.department_id),
                       "role_id": str(_default_role_id(session)), "preferred_language": "en"}
    [(kind, recipient, subject, body)] = session.execute(
        text("SELECT email_notification_kind, recipient_address, email_subject, html_body FROM email_notification_deliveries")
    ).all()
    assert (kind, recipient, subject) == ("employee_account_invitation", "Sara@Example.test", "Set your password for Test tenant")
    assert 'href="http://localhost:5173/password-reset/confirm?tenant=test-tenant&amp;token=' in body
    assert "&amp;welcome=1" in body and "72 hours" in body


def test_an_edit_is_saved_with_its_audit_entry(tenant_database_session) -> None:
    from core_service.authentication.account_type import AccountType
    from core_service.authentication.user_accounts.employee_account_management import EmployeeAccountForm
    from core_service.authentication.user_accounts.user_account import InterfaceLanguage
    from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account

    session = tenant_database_session
    admin = add_test_account(session, AccountType.TENANT_ADMIN, "مدير")
    billing, support = _add_department(session, "Billing"), _add_department(session, "Support")
    session.commit()
    management, tenant = _management_of_a_real_unit_of_work(session)
    created = management.create_employee_account(
        EmployeeAccountForm("سارة", "sara@example.test", billing.department_id, _default_role_id(session), InterfaceLanguage.ARABIC),
        admin.user_account_id, tenant.tenant_id,
    )
    session.commit()

    management.revise_employee_account(
        created.user_account_id, {"department_id": support.department_id, "display_name": "سارة أحمد"}, admin.user_account_id
    )
    session.commit()

    saved = SqlAlchemyUserAccountRepository(session).find_active_user_account(created.user_account_id)
    assert (saved.display_name, saved.department_id, saved.email) == ("سارة أحمد", support.department_id, "sara@example.test")
    _, (action, complaint_id, performed_by, details) = _employee_audit_entries(session)
    assert (action, complaint_id, performed_by) == ("employee_account_revised", None, admin.user_account_id)
    assert details == {"employee_account_id": str(created.user_account_id), "display_name": "سارة أحمد",
                       "department_id": str(support.department_id)}


def test_only_an_employee_account_is_locked_for_editing(tenant_database_session) -> None:
    from core_service.authentication.account_type import AccountType
    from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account

    session = tenant_database_session
    admin = add_test_account(session, AccountType.TENANT_ADMIN, "مدير")
    customer = add_test_account(session, AccountType.CUSTOMER, "زبون")
    employee = add_test_account(session, AccountType.TENANT_EMPLOYEE, "موظف")
    session.commit()
    accounts = SqlAlchemyUserAccountRepository(session)

    assert accounts.lock_employee_account(admin.user_account_id) is None
    assert accounts.lock_employee_account(customer.user_account_id) is None
    assert accounts.lock_employee_account(uuid4()) is None
    assert accounts.lock_employee_account(employee.user_account_id) == employee


# --- Deactivation and reactivation (FR-06): what the repositories read and write ---


def test_inactive_employees_are_listed_only_when_asked(tenant_database_session) -> None:
    from core_service.authentication.account_type import AccountType
    from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account

    session = tenant_database_session
    accounts = SqlAlchemyUserAccountRepository(session)
    active = add_test_account(session, AccountType.TENANT_EMPLOYEE, "أ موظف نشط")
    inactive = add_test_account(session, AccountType.TENANT_EMPLOYEE, "ب موظف معطّل")
    accounts.save_employee_account_activity(inactive.user_account_id, False)

    assert [account.user_account_id for account in accounts.list_employee_accounts(False)] == [active.user_account_id]
    listed = accounts.list_employee_accounts(True)
    assert [(account.user_account_id, account.is_active) for account in listed] == [
        (active.user_account_id, True), (inactive.user_account_id, False)]
    assert accounts.find_active_user_account(inactive.user_account_id) is None

    accounts.save_employee_account_activity(inactive.user_account_id, True)
    assert accounts.find_active_user_account(inactive.user_account_id) is not None


def test_unclosed_assigned_complaints_are_counted(tenant_database_session) -> None:
    from sqlalchemy import text

    from core_service.authentication.account_type import AccountType
    from core_service.repositories.complaint_lifecycle.complaint_record_repository import SqlAlchemyComplaintRecordRepository
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account, add_test_complaint

    session = tenant_database_session
    complaints = SqlAlchemyComplaintRecordRepository(session)
    employee = add_test_account(session, AccountType.TENANT_EMPLOYEE, "ليلى")
    other = add_test_account(session, AccountType.TENANT_EMPLOYEE, "خالد")
    for status in ("new", "in_progress", "resolved", "closed"):
        complaint_id, _ = add_test_complaint(session)
        complaints.assign_employee(complaint_id, employee.user_account_id)
        session.execute(text("UPDATE complaints SET status = CAST(:status AS complaint_status) WHERE complaint_id = :id"),
                        {"status": status, "id": complaint_id})
    other_complaint_id, _ = add_test_complaint(session)
    complaints.assign_employee(other_complaint_id, other.user_account_id)

    assert complaints.count_unclosed_complaints_assigned_to(employee.user_account_id) == 3
    assert complaints.count_unclosed_complaints_assigned_to(uuid4()) == 0


def test_delegations_of_an_account_are_removed_and_returned(tenant_database_session) -> None:
    from datetime import UTC, datetime

    from core_service.authentication.account_type import AccountType
    from core_service.authentication.permission_catalog import PermissionCode
    from core_service.authentication.permission_delegations.permission_delegation import PermissionDelegation
    from core_service.repositories.authentication.permission_delegation_repository import (
        SqlAlchemyPermissionDelegationRepository,
    )
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account

    session = tenant_database_session
    delegations = SqlAlchemyPermissionDelegationRepository(session)
    admin = add_test_account(session, AccountType.TENANT_ADMIN, "مدير")
    employee = add_test_account(session, AccountType.TENANT_EMPLOYEE, "ليلى")
    other = add_test_account(session, AccountType.TENANT_EMPLOYEE, "خالد")
    for delegate in (employee, other):
        delegations.add_permission_delegation(PermissionDelegation(
            uuid4(), delegate.user_account_id, PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN, admin.user_account_id,
            datetime.now(UTC)))

    removed = delegations.remove_permission_delegations_of(employee.user_account_id)

    assert removed == [PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN]
    assert delegations.delegated_permission_codes_of(employee.user_account_id) == frozenset()
    assert delegations.delegated_permission_codes_of(other.user_account_id) == {PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN}
    assert delegations.remove_permission_delegations_of(employee.user_account_id) == []


def test_unassigning_clears_the_employee(tenant_database_session) -> None:
    from core_service.authentication.account_type import AccountType
    from core_service.repositories.complaint_lifecycle.complaint_record_repository import SqlAlchemyComplaintRecordRepository
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account, add_test_complaint

    session = tenant_database_session
    complaints = SqlAlchemyComplaintRecordRepository(session)
    employee = add_test_account(session, AccountType.TENANT_EMPLOYEE, "ليلى")
    complaint_id, _ = add_test_complaint(session)
    complaints.assign_employee(complaint_id, employee.user_account_id)

    complaints.unassign_employee(complaint_id)

    assert complaints.find_complaint_visibility_facts(complaint_id).assigned_employee_account_id is None
