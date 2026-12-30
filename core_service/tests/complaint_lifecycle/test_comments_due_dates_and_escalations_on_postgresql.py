"""FR-18, FR-34, FR-39 on PostgreSQL: the tables of migration 0018.

Runs on tenant databases provisioned for the test session (TEST_POSTGRESQL_ADMIN_URL); skipped without it.

Sprint 5 (complaint handling): comments, due dates and escalations stored and read. Their audit entries (FR-23)
and the overdue filter in SQL return with Sprint 6.
"""

from datetime import UTC, date, datetime

import pytest

pytestmark = pytest.mark.requires_tenant_database


def test_internal_comments_are_stored_changed_and_deleted(tenant_database_session) -> None:
    from core_service.complaint_lifecycle.internal_comment_posting import InternalCommentPosting
    from core_service.repositories.complaint_lifecycle.internal_comment_repository import SqlAlchemyInternalCommentRepository
    from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher, DomainEventSubscriptions
    from core_service.authentication.account_type import AccountType
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account, add_test_complaint

    session = tenant_database_session
    complaint_id, _ = add_test_complaint(session)
    employee = add_test_account(session, AccountType.TENANT_EMPLOYEE, "موظف الفوترة")
    comments = SqlAlchemyInternalCommentRepository(session)
    posting = InternalCommentPosting(comments, comments, DomainEventDispatcher(DomainEventSubscriptions()))

    first = posting.post_internal_comment(complaint_id, employee.user_account_id, "أول")
    second = posting.post_internal_comment(complaint_id, employee.user_account_id, "ثان")
    revised = posting.revise_internal_comment(complaint_id, first.internal_comment_id, employee.user_account_id, "معدل")
    posting.delete_internal_comment(complaint_id, second.internal_comment_id, employee.user_account_id)

    [stored] = posting.list_internal_comments(complaint_id)
    assert (stored.internal_comment_id, stored.comment_text) == (first.internal_comment_id, "معدل")
    assert stored.edited_at == revised.edited_at


def test_the_due_date_follows_the_priority_level_until_a_person_sets_it(tenant_database_session) -> None:
    from sqlalchemy import text

    from core_service.complaint_lifecycle.complaint_due_date_management import (
        ComplaintDueDateManagement,
        subscribe_due_dates_to_priority_levels,
    )
    from core_service.complaint_lifecycle.complaint_domain_events import ComplaintPriorityLevelAssigned
    from core_service.complaint_lifecycle.complaint_enums import PriorityAssignmentState
    from core_service.repositories.complaint_lifecycle.complaint_record_repository import SqlAlchemyComplaintRecordRepository
    from core_service.event_publisher_consumer.domain_event_dispatcher import (
        DomainEventDispatcher,
        DomainEventSubscriptions,
        FollowUpEventDispatch,
    )
    from core_service.authentication.account_type import AccountType
    from core_service.repositories.tenant_setup.priority_level_repository import SqlAlchemyPriorityLevelRepository
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account, add_test_complaint

    session = tenant_database_session
    complaint_id, _ = add_test_complaint(session)
    session.execute(text("UPDATE complaints SET submitted_at = '2026-11-24 22:30+00' WHERE complaint_id = :id"),
                    {"id": complaint_id})  # 25 November in Damascus
    levels = SqlAlchemyPriorityLevelRepository(session)
    level = levels.list_active_priority_levels()[0]
    session.execute(text("UPDATE priority_levels SET due_within_days = 3 WHERE priority_level_id = :id"),
                    {"id": level.priority_level_id})
    assert levels.find_priority_level(level.priority_level_id).due_within_days == 3

    complaints = SqlAlchemyComplaintRecordRepository(session)
    subscriptions = DomainEventSubscriptions()
    management = ComplaintDueDateManagement(
        complaints, levels, lambda: "Asia/Damascus", FollowUpEventDispatch(subscriptions),
        lambda: datetime(2026, 11, 25, 6, 0, tzinfo=UTC),
    )
    subscribe_due_dates_to_priority_levels(subscriptions, management)
    dispatcher = DomainEventDispatcher(subscriptions)

    dispatcher.dispatch(ComplaintPriorityLevelAssigned(
        complaint_id, level.priority_level_id, PriorityAssignmentState.ASSIGNED_BY_AI, None
    ))
    assert complaints.find_complaint_summary(complaint_id).due_date == date(2026, 11, 28)

    admin = add_test_account(session, AccountType.TENANT_ADMIN, "مدير الجهة")
    management.set_due_date(complaint_id, date(2026, 12, 5), admin.user_account_id)
    dispatcher.dispatch(ComplaintPriorityLevelAssigned(
        complaint_id, level.priority_level_id, PriorityAssignmentState.ASSIGNED_MANUALLY, admin.user_account_id
    ))

    facts = complaints.lock_complaint_due_date(complaint_id)
    assert (facts.due_date, facts.due_date_set_manually) == (date(2026, 12, 5), True)


def test_an_escalation_is_stored_and_listed(tenant_database_session) -> None:
    from core_service.complaint_lifecycle.complaint_escalation import ComplaintEscalationRecorder
    from core_service.repositories.complaint_lifecycle.complaint_escalation_tables import SqlAlchemyComplaintEscalationRepository
    from core_service.repositories.complaint_lifecycle.complaint_record_repository import SqlAlchemyComplaintRecordRepository
    from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher, DomainEventSubscriptions
    from core_service.authentication.account_type import AccountType
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account, add_test_complaint

    session = tenant_database_session
    complaint_id, _ = add_test_complaint(session)
    employee = add_test_account(session, AccountType.TENANT_EMPLOYEE, "موظف الفوترة")
    SqlAlchemyComplaintRecordRepository(session).assign_employee(complaint_id, employee.user_account_id)
    recorder = ComplaintEscalationRecorder(
        SqlAlchemyComplaintEscalationRepository(session), DomainEventDispatcher(DomainEventSubscriptions())
    )

    escalation = recorder.escalate_to_tenant_admin(complaint_id, employee.user_account_id, "يحتاج موافقة المدير")

    assert recorder.list_complaint_escalations(complaint_id) == [escalation]


def test_the_default_role_holds_the_three_new_permission_codes(tenant_database_session) -> None:
    from core_service.authentication.permission_catalog import EMPLOYEE_PERMISSION_CODES
    from core_service.repositories.authentication.role_repository import SqlAlchemyRoleRepository

    assert SqlAlchemyRoleRepository(tenant_database_session).find_default_role().permission_codes == EMPLOYEE_PERMISSION_CODES


def test_a_priority_level_s_days_stay_between_1_and_365(tenant_database_session) -> None:
    from sqlalchemy import text
    from sqlalchemy.exc import IntegrityError

    session = tenant_database_session
    with pytest.raises(IntegrityError), session.begin_nested():
        session.execute(text("UPDATE priority_levels SET due_within_days = 366"))
