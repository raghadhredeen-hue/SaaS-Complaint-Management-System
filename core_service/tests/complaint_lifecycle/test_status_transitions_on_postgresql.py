"""The status-transition use cases end to end on PostgreSQL (ADR-015).

Runs on a tenant database provisioned for the test session (TEST_POSTGRESQL_ADMIN_URL); skipped
without it. The test creates the data it needs, and everything is rolled back.
"""

from datetime import UTC, datetime

import pytest

pytestmark = pytest.mark.requires_tenant_database


@pytest.fixture
def new_complaint(tenant_database_session):
    from core_service.tests.database_fixtures.tenant_test_data import add_test_complaint

    return add_test_complaint(tenant_database_session)


@pytest.fixture
def recorder(tenant_database_session):
    from core_service.complaint_lifecycle.complaint_lifecycle_dependencies import (
        complaint_status_transition_recorder_for,
    )
    from core_service.event_publisher_consumer.domain_event_dispatcher import (
        DomainEventDispatcher,
        DomainEventSubscriptions,
    )

    return complaint_status_transition_recorder_for(
        tenant_database_session, DomainEventDispatcher(DomainEventSubscriptions())
    )


def test_recorded_transition_is_stored_and_becomes_the_current_status(
    tenant_database_session, recorder, new_complaint
) -> None:
    from sqlalchemy import text

    from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus

    complaint_id, account_id = new_complaint
    started = datetime.now(UTC)

    recorder.record_transition(complaint_id, ComplaintStatus.IN_PROGRESS, account_id)
    recorder.record_transition(
        complaint_id, ComplaintStatus.RESOLVED, account_id, resolution_summary="استُبدل الجهاز"
    )

    current_status = tenant_database_session.execute(
        text("SELECT status FROM complaints WHERE complaint_id = :id"), {"id": complaint_id}
    ).scalar_one()
    stored = tenant_database_session.execute(
        text(
            "SELECT previous_status, new_status FROM complaint_status_transitions "
            "WHERE complaint_id = :id AND changed_at >= :started ORDER BY changed_at"
        ),
        {"id": complaint_id, "started": started},
    ).all()
    assert current_status == "resolved"
    assert [tuple(row) for row in stored] == [("new", "in_progress"), ("in_progress", "resolved")]


def test_documented_resolution_keeps_the_summary(tenant_database_session, recorder, new_complaint) -> None:
    from sqlalchemy import text

    from core_service.complaint_lifecycle.complaint_resolution import ComplaintResolution
    from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
    from core_service.repositories.complaint_lifecycle.complaint_record_repository import SqlAlchemyComplaintRecordRepository

    complaint_id, account_id = new_complaint
    recorder.record_transition(complaint_id, ComplaintStatus.IN_PROGRESS, account_id)

    ComplaintResolution(SqlAlchemyComplaintRecordRepository(tenant_database_session), recorder).resolve_complaint(
        complaint_id, "  أُعيد المبلغ  ", account_id
    )

    summary = tenant_database_session.execute(
        text("SELECT resolution_summary FROM complaints WHERE complaint_id = :id"), {"id": complaint_id}
    ).scalar_one()
    assert summary == "أُعيد المبلغ"


def test_recording_holds_the_complaint_row_lock_until_the_transaction_ends(provisioned_tenant_database_urls) -> None:
    """A second request on the same complaint has to wait, so it reads the status the first one left.

    The second connection must see the complaint, so it is committed first, in the last test
    tenant database (dropped with the others at the end of the session).
    """
    from sqlalchemy import create_engine, text
    from sqlalchemy.exc import OperationalError
    from sqlalchemy.orm import Session

    from core_service.complaint_lifecycle.complaint_lifecycle_dependencies import (
        complaint_status_transition_recorder_for,
    )
    from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
    from core_service.event_publisher_consumer.domain_event_dispatcher import (
        DomainEventDispatcher,
        DomainEventSubscriptions,
    )
    from core_service.tests.database_fixtures.tenant_test_data import add_test_complaint

    engine = create_engine(provisioned_tenant_database_urls[-1])
    try:
        with Session(engine) as setup_session, setup_session.begin():
            complaint_id, account_id = add_test_complaint(setup_session)

        with Session(engine) as first_request, first_request.begin():
            recorder = complaint_status_transition_recorder_for(
                first_request, DomainEventDispatcher(DomainEventSubscriptions())
            )
            recorder.record_transition(complaint_id, ComplaintStatus.IN_PROGRESS, account_id)

            with engine.connect() as second_request, pytest.raises(OperationalError, match="could not obtain lock"):
                second_request.execute(
                    text("SELECT status FROM complaints WHERE complaint_id = :id FOR UPDATE NOWAIT"),
                    {"id": complaint_id},
                )
            first_request.rollback()
    finally:
        engine.dispose()


def test_reopening_a_closed_complaint_of_a_deactivated_employee_unassigns_it(
    tenant_database_session, new_complaint
) -> None:
    """FR-06: the unassignment subscribed as in production, on the tenant schema (its audit entry: Sprint 6)."""
    from core_service.authentication.account_type import AccountType
    from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
    from core_service.complaint_lifecycle.complaint_lifecycle_dependencies import (
        complaint_status_transition_recorder_for,
    )
    from core_service.complaint_lifecycle.reopened_complaint_unassignment import (
        ReopenedComplaintUnassignment,
        subscribe_reopened_complaint_unassignment,
    )
    from core_service.event_publisher_consumer.domain_event_dispatcher import (
        DomainEventDispatcher,
        DomainEventSubscriptions,
        FollowUpEventDispatch,
    )
    from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
    from core_service.repositories.complaint_lifecycle.complaint_record_repository import (
        SqlAlchemyComplaintRecordRepository,
    )
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account

    complaint_id, _customer_id = new_complaint
    admin = add_test_account(tenant_database_session, AccountType.TENANT_ADMIN, "مدير")
    employee = add_test_account(tenant_database_session, AccountType.TENANT_EMPLOYEE, "ليلى")
    complaints = SqlAlchemyComplaintRecordRepository(tenant_database_session)
    accounts = SqlAlchemyUserAccountRepository(tenant_database_session)
    subscriptions = DomainEventSubscriptions()
    subscribe_reopened_complaint_unassignment(subscriptions, ReopenedComplaintUnassignment(
        complaints, accounts, complaints, FollowUpEventDispatch(subscriptions)))
    recorder = complaint_status_transition_recorder_for(tenant_database_session, DomainEventDispatcher(subscriptions))
    complaints.assign_employee(complaint_id, employee.user_account_id)
    recorder.record_transition(complaint_id, ComplaintStatus.CLOSED, admin.user_account_id, transition_reason="مكررة")
    accounts.save_employee_account_activity(employee.user_account_id, is_active=False)

    recorder.record_transition(complaint_id, ComplaintStatus.IN_PROGRESS, admin.user_account_id, transition_reason="لم تُحل")

    assert complaints.find_complaint_visibility_facts(complaint_id).assigned_employee_account_id is None
