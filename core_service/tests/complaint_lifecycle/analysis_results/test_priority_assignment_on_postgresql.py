"""`ComplaintPriorityAssignment` end to end on PostgreSQL (ADR-016).

Runs on a tenant database provisioned for the test session (TEST_POSTGRESQL_ADMIN_URL); skipped
without it. The test creates the data it needs, and everything is rolled back.
"""

from uuid import uuid4

import pytest

pytestmark = pytest.mark.requires_tenant_database


@pytest.fixture
def complaint_id(tenant_database_session):
    from core_service.tests.database_fixtures.tenant_test_data import add_test_complaint

    complaint_id, _customer_id = add_test_complaint(tenant_database_session)
    return complaint_id


def _priority_assignment(session):
    from core_service.complaint_lifecycle.complaint_lifecycle_dependencies import complaint_priority_assignment_for
    from core_service.event_publisher_consumer.domain_event_dispatcher import (
        DomainEventDispatcher,
        DomainEventSubscriptions,
    )

    return complaint_priority_assignment_for(session, DomainEventDispatcher(DomainEventSubscriptions()))


def _stored_priority(session, complaint_id):
    from sqlalchemy import text

    return tuple(
        session.execute(
            text("SELECT priority_level_id, priority_assignment_state FROM complaints WHERE complaint_id = :id"),
            {"id": complaint_id},
        ).one()
    )


def test_ai_result_then_manual_choice_are_stored_and_the_manual_one_wins(tenant_database_session, complaint_id) -> None:
    from core_service.repositories.tenant_setup.priority_level_repository import SqlAlchemyPriorityLevelRepository

    levels = {level.name_en: level.priority_level_id
              for level in SqlAlchemyPriorityLevelRepository(tenant_database_session).list_active_priority_levels()}
    priority_assignment = _priority_assignment(tenant_database_session)

    priority_assignment.assign_from_ai_analysis(complaint_id, levels["High"], priority_assessment_failed=False)
    assert _stored_priority(tenant_database_session, complaint_id) == (levels["High"], "assigned_by_ai")

    priority_assignment.assign_manually(complaint_id, levels["Low"], uuid4())
    applied = priority_assignment.assign_from_ai_analysis(complaint_id, levels["High"], priority_assessment_failed=False)

    assert applied is False
    assert _stored_priority(tenant_database_session, complaint_id) == (levels["Low"], "assigned_manually")


def test_overdue_fallback_uses_the_seeded_fallback_level(tenant_database_session, complaint_id) -> None:
    from sqlalchemy import text

    tenant_database_session.execute(
        text("UPDATE complaints SET priority_assignment_state = 'awaiting_analysis', priority_level_id = NULL "
             "WHERE complaint_id = :id"),
        {"id": complaint_id},
    )

    _priority_assignment(tenant_database_session).assign_fallback_for_overdue_analysis(complaint_id)

    level_id, state = _stored_priority(tenant_database_session, complaint_id)
    fallback_name = tenant_database_session.execute(
        text("SELECT name_en FROM priority_levels WHERE priority_level_id = :id"), {"id": level_id}
    ).scalar_one()
    assert (fallback_name, state) == ("Medium", "defaulted_needs_review")
