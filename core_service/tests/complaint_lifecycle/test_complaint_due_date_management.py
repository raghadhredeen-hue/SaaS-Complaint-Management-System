"""FR-34: the due date comes from the priority level's days, or from a person; a person's date is kept."""

from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from core_service.complaint_lifecycle.complaint_domain_errors import ComplaintDueDateInPast
from core_service.complaint_lifecycle.complaint_domain_events import ComplaintDueDateSet, ComplaintPriorityLevelAssigned
from core_service.complaint_lifecycle.complaint_due_date_management import (
    ComplaintDueDateManagement,
    subscribe_due_dates_to_priority_levels,
)
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus, PriorityAssignmentState
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
    FollowUpEventDispatch,
)
from core_service.tenant_setup.priority_level import PriorityLevel
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import InMemoryComplaintRecordRepository
from core_service.tests.in_memory_repositories.in_memory_priority_level_repository import InMemoryPriorityLevelRepository

TIME_ZONE = "Asia/Damascus"  # UTC+3
# 22:30 UTC on 24 November is already 25 November in Damascus: the tenant's calendar decides the day.
SUBMITTED_AT = datetime(2026, 11, 24, 22, 30, tzinfo=UTC)
NOW = datetime(2026, 11, 25, 6, 0, tzinfo=UTC)  # 25 November in Damascus
TENANT_TODAY = date(2026, 11, 25)


def _level(name: str, days: int | None) -> PriorityLevel:
    return PriorityLevel(uuid4(), name, name, Decimal("0"), (), False, True, days)


URGENT = _level("عاجلة", 2)
NORMAL = _level("عادية", 7)
WITHOUT_DAYS = _level("بلا مهلة", None)


class Setting:
    def __init__(self) -> None:
        self.complaints = InMemoryComplaintRecordRepository()
        self.events: list[ComplaintDueDateSet] = []
        subscriptions = DomainEventSubscriptions()
        subscriptions.subscribe_in_transaction(ComplaintDueDateSet, self.events.append)
        self.management = ComplaintDueDateManagement(
            self.complaints,
            InMemoryPriorityLevelRepository([URGENT, NORMAL, WITHOUT_DAYS]),
            lambda: TIME_ZONE,
            FollowUpEventDispatch(subscriptions),
            lambda: NOW,
        )
        subscribe_due_dates_to_priority_levels(subscriptions, self.management)
        self.dispatcher = DomainEventDispatcher(subscriptions)
        self.complaint = self.complaints.add_complaint(submitted_at=SUBMITTED_AT)

    def assign_priority(self, level: PriorityLevel) -> None:
        """What `ComplaintPriorityAssignment` dispatches, by the AI, the fallback or a person."""
        self.dispatcher.dispatch(ComplaintPriorityLevelAssigned(
            self.complaint.complaint_id, level.priority_level_id, PriorityAssignmentState.ASSIGNED_BY_AI, None
        ))


@pytest.fixture
def setting() -> Setting:
    return Setting()


def test_the_priority_level_sets_the_due_date_from_the_submission_day_in_the_tenant_calendar(setting) -> None:
    setting.assign_priority(URGENT)

    assert setting.complaint.due_date == date(2026, 11, 27)  # 25 November (Damascus) + 2 days
    assert setting.complaint.due_date_set_manually is False
    assert setting.events == [ComplaintDueDateSet(setting.complaint.complaint_id, date(2026, 11, 27), None, None)]


def test_a_new_priority_level_recomputes_a_due_date_that_came_from_a_level(setting) -> None:
    setting.assign_priority(URGENT)

    setting.assign_priority(NORMAL)

    assert setting.complaint.due_date == date(2026, 12, 2)
    assert setting.events[-1] == ComplaintDueDateSet(
        setting.complaint.complaint_id, date(2026, 12, 2), date(2026, 11, 27), None
    )


def test_a_level_without_days_leaves_no_due_date(setting) -> None:
    setting.assign_priority(URGENT)

    setting.assign_priority(WITHOUT_DAYS)

    assert setting.complaint.due_date is None


def test_the_same_due_date_again_dispatches_nothing(setting) -> None:
    setting.assign_priority(URGENT)
    setting.assign_priority(URGENT)

    assert len(setting.events) == 1


def test_a_person_sets_a_due_date_and_a_later_priority_keeps_it(setting) -> None:
    person_id = uuid4()
    setting.assign_priority(URGENT)

    setting.management.set_due_date(setting.complaint.complaint_id, date(2026, 12, 10), person_id)
    setting.assign_priority(NORMAL)

    assert (setting.complaint.due_date, setting.complaint.due_date_set_manually) == (date(2026, 12, 10), True)
    assert setting.events[-1] == ComplaintDueDateSet(
        setting.complaint.complaint_id, date(2026, 12, 10), date(2026, 11, 27), person_id
    )


def test_today_in_the_tenant_calendar_is_accepted(setting) -> None:
    setting.management.set_due_date(setting.complaint.complaint_id, TENANT_TODAY, uuid4())

    assert setting.complaint.due_date == TENANT_TODAY


def test_a_day_before_today_is_refused(setting) -> None:
    with pytest.raises(ComplaintDueDateInPast) as raised:
        setting.management.set_due_date(setting.complaint.complaint_id, date(2026, 11, 24), uuid4())

    assert raised.value.details == {"due_date": "2026-11-24", "tenant_today": "2026-11-25"}
    assert setting.complaint.due_date is None
    assert setting.events == []


def test_a_person_clears_the_due_date_and_the_priority_does_not_bring_it_back(setting) -> None:
    setting.assign_priority(URGENT)

    setting.management.set_due_date(setting.complaint.complaint_id, None, uuid4())
    setting.assign_priority(NORMAL)

    assert (setting.complaint.due_date, setting.complaint.due_date_set_manually) == (None, True)


@pytest.mark.parametrize(("status", "due_date", "overdue"), [
    (ComplaintStatus.IN_PROGRESS, date(2026, 11, 24), True),
    (ComplaintStatus.IN_PROGRESS, TENANT_TODAY, False),  # due today is not late yet
    (ComplaintStatus.RESOLVED, date(2026, 11, 24), False),
    (ComplaintStatus.CLOSED, date(2026, 11, 24), False),
    (ComplaintStatus.NEW, None, False),
])
def test_overdue_means_past_its_day_and_still_open(status, due_date, overdue) -> None:
    complaints = InMemoryComplaintRecordRepository()
    complaint = complaints.add_complaint(status=status, due_date=due_date)

    assert complaints.find_complaint_summary(complaint.complaint_id).is_overdue_on(TENANT_TODAY) is overdue
