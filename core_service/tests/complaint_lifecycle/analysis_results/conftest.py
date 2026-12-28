import pytest

from core_service.complaint_lifecycle.complaint_priority_assignment import ComplaintPriorityAssignment
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
from core_service.tests.domain_event_recording import dispatcher_recording_every_event
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import InMemoryComplaintRecordRepository
from core_service.tests.in_memory_repositories.in_memory_priority_level_repository import InMemoryPriorityLevelRepository


@pytest.fixture
def priority_levels(seeded_priority_levels) -> InMemoryPriorityLevelRepository:
    return InMemoryPriorityLevelRepository(seeded_priority_levels)


@pytest.fixture
def complaints() -> InMemoryComplaintRecordRepository:
    return InMemoryComplaintRecordRepository()


@pytest.fixture
def dispatched_events() -> list[object]:
    return []


@pytest.fixture
def domain_event_dispatcher(dispatched_events) -> DomainEventDispatcher:
    return dispatcher_recording_every_event(dispatched_events)


@pytest.fixture
def priority_assignment(complaints, priority_levels, domain_event_dispatcher) -> ComplaintPriorityAssignment:
    return ComplaintPriorityAssignment(complaints, priority_levels, domain_event_dispatcher)


@pytest.fixture
def level_id_named(priority_levels):
    def find(name_en: str):
        return next(level.priority_level_id for level in priority_levels.list_all_priority_levels() if level.name_en == name_en)

    return find
