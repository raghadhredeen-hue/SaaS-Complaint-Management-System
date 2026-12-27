"""One contract, two implementations (LSP) for status transitions.

The SQLAlchemy run uses a tenant database provisioned for the test session
(TEST_POSTGRESQL_ADMIN_URL); it is skipped without it.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus as Status
from core_service.complaint_lifecycle.complaint_status_transition import ComplaintStatusTransition
from core_service.tests.in_memory_repositories.in_memory_complaint_status_transition_repository import (
    InMemoryComplaintStatusTransitionRepository,
)


@dataclass
class TransitionRepositoryUnderTest:
    repository: object
    complaint_id: UUID
    account_id: UUID


@pytest.fixture(params=["in_memory", pytest.param("sqlalchemy", marks=pytest.mark.requires_tenant_database)])
def transition_repository_under_test(request) -> TransitionRepositoryUnderTest:
    if request.param == "in_memory":
        return TransitionRepositoryUnderTest(InMemoryComplaintStatusTransitionRepository(), uuid4(), uuid4())

    session = request.getfixturevalue("tenant_database_session")  # skips without a database
    from core_service.repositories.complaint_lifecycle.complaint_status_transition_repository import (
        SqlAlchemyComplaintStatusTransitionRepository,
    )

    from core_service.tests.database_fixtures.tenant_test_data import add_test_complaint

    complaint_id, customer_id = add_test_complaint(session)
    return TransitionRepositoryUnderTest(SqlAlchemyComplaintStatusTransitionRepository(session), complaint_id, customer_id)


def _transition(under_test: TransitionRepositoryUnderTest, previous_status, new_status, minutes_from_now: int, reason=None):
    return ComplaintStatusTransition(
        complaint_status_transition_id=uuid4(),
        complaint_id=under_test.complaint_id,
        previous_status=previous_status,
        new_status=new_status,
        changed_by_account_id=under_test.account_id,
        changed_at=datetime.now(UTC) + timedelta(days=3650, minutes=minutes_from_now),
        transition_reason=reason,
    )


def test_appended_transitions_are_read_back_oldest_first(transition_repository_under_test) -> None:
    later = _transition(transition_repository_under_test, Status.IN_PROGRESS, Status.RESOLVED, minutes_from_now=2)
    earlier = _transition(transition_repository_under_test, Status.NEW, Status.IN_PROGRESS, minutes_from_now=1, reason="بدأ العمل")

    transition_repository_under_test.repository.append_transition(later)
    transition_repository_under_test.repository.append_transition(earlier)

    read_back = transition_repository_under_test.repository.list_transitions_of_complaint(transition_repository_under_test.complaint_id)
    assert read_back[-2:] == [earlier, later]


def test_transitions_of_another_complaint_are_not_mixed_in(transition_repository_under_test) -> None:
    transition_repository_under_test.repository.append_transition(
        _transition(transition_repository_under_test, Status.NEW, Status.IN_PROGRESS, minutes_from_now=1)
    )

    assert transition_repository_under_test.repository.list_transitions_of_complaint(uuid4()) == []


def test_the_repository_offers_no_way_to_change_or_remove_a_transition(transition_repository_under_test) -> None:
    public_methods = {name for name in dir(transition_repository_under_test.repository) if not name.startswith("_")}

    assert public_methods == {"append_transition", "list_transitions_of_complaint"}
