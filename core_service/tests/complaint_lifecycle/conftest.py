"""Shared fixtures of the complaint lifecycle tests.

Sprint 3 (complaint submission): the recorder of the registration row and what it writes to. The resolution's
fixture returns with the complaint handling (Sprint 5).
"""

from datetime import UTC, datetime, timedelta

import pytest

from core_service.complaint_lifecycle.complaint_domain_events import ComplaintStatusTransitionRecorded
from core_service.complaint_lifecycle.complaint_status_transition_recording import ComplaintStatusTransitionRecorder
from core_service.complaint_lifecycle.complaint_status_transition_rules import ComplaintStatusTransitionPolicy
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import InMemoryComplaintRecordRepository
from core_service.tests.in_memory_repositories.in_memory_complaint_status_transition_repository import (
    InMemoryComplaintStatusTransitionRepository,
)


@pytest.fixture
def complaints() -> InMemoryComplaintRecordRepository:
    return InMemoryComplaintRecordRepository()


@pytest.fixture
def status_transition_repository() -> InMemoryComplaintStatusTransitionRepository:
    return InMemoryComplaintStatusTransitionRepository()


@pytest.fixture
def recorded_events() -> list[ComplaintStatusTransitionRecorded]:
    return []


@pytest.fixture
def domain_event_dispatcher(recorded_events) -> DomainEventDispatcher:
    subscriptions = DomainEventSubscriptions()
    subscriptions.subscribe_in_transaction(ComplaintStatusTransitionRecorded, recorded_events.append)
    return DomainEventDispatcher(subscriptions)


@pytest.fixture
def ticking_clock():
    """Every call returns one minute later than the previous call."""
    moments = (datetime(2026, 11, 13, 9, 0, tzinfo=UTC) + timedelta(minutes=step) for step in range(10_000))
    return lambda: next(moments)


@pytest.fixture
def recorder(status_transition_repository, domain_event_dispatcher, ticking_clock) -> ComplaintStatusTransitionRecorder:
    return ComplaintStatusTransitionRecorder(
        status_transition_repository, ComplaintStatusTransitionPolicy(), domain_event_dispatcher, ticking_clock
    )
