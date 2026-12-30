"""`ComplaintDueDateManagement`: the day a complaint is due (FR-34), set by a person or from its priority level.

- A person (the tenant admin, or the assigned employee holding `complaint_due_date.set`)
  sets or clears it; a date they set is today or later in the tenant's calendar. From
  then on the date is theirs (`due_date_set_manually`): a later priority never changes it.
- Otherwise each priority level assigned to the complaint (by the AI, the fallback or a
  person) sets it to the submission day plus the level's `due_within_days`, in the
  tenant's calendar; a level without days leaves the complaint without a due date. This
  reacts to `ComplaintPriorityLevelAssigned`, so the priority writer is not changed (OCP).

A complaint is overdue when its day has passed and it is neither resolved nor closed
(`ComplaintSummary.is_overdue_on`). Every change dispatches `ComplaintDueDateSet`.
"""

from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from core_service.complaint_lifecycle.complaint_domain_errors import ComplaintDueDateInPast
from core_service.complaint_lifecycle.complaint_domain_events import ComplaintDueDateSet, ComplaintPriorityLevelAssigned
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.repositories.complaint_lifecycle.complaint_record_repository_protocols import ComplaintDueDateWriter
from core_service.repositories.tenant_setup.priority_level_repository_protocols import PriorityLevelReader
from core_service.tenant_setup.tenant_time_zone import tenant_today


def _utc_now() -> datetime:
    return datetime.now(UTC)


class ComplaintDueDateManagement:
    def __init__(
        self,
        complaint_due_date_writer: ComplaintDueDateWriter,
        priority_level_reader: PriorityLevelReader,
        tenant_time_zone: Callable[[], str],
        domain_event_dispatcher: DomainEventDispatcher,
        current_time: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._writer = complaint_due_date_writer
        self._priority_level_reader = priority_level_reader
        self._tenant_time_zone = tenant_time_zone
        self._dispatcher = domain_event_dispatcher
        self._current_time = current_time

    def set_due_date(self, complaint_id: UUID, due_date: date | None, set_by_account_id: UUID) -> None:
        today = tenant_today(self._tenant_time_zone(), self._current_time())
        if due_date is not None and due_date < today:
            raise ComplaintDueDateInPast(due_date, today)
        facts = self._writer.lock_complaint_due_date(complaint_id)
        self._writer.write_complaint_due_date(complaint_id, due_date, set_manually=True)
        if facts.due_date != due_date or not facts.due_date_set_manually:
            self._dispatcher.dispatch(ComplaintDueDateSet(complaint_id, due_date, facts.due_date, set_by_account_id))

    def apply_priority_level_days(self, assigned: ComplaintPriorityLevelAssigned) -> None:
        facts = self._writer.lock_complaint_due_date(assigned.complaint_id)
        if facts.due_date_set_manually:
            return
        level = self._priority_level_reader.find_priority_level(assigned.priority_level_id)
        days = level.due_within_days if level is not None else None
        submission_day = tenant_today(self._tenant_time_zone(), facts.submitted_at)
        due_date = submission_day + timedelta(days=days) if days else None
        if due_date != facts.due_date:
            self._writer.write_complaint_due_date(assigned.complaint_id, due_date, set_manually=False)
            self._dispatcher.dispatch(ComplaintDueDateSet(assigned.complaint_id, due_date, facts.due_date, None))


def subscribe_due_dates_to_priority_levels(
    subscriptions: DomainEventSubscriptions, complaint_due_date_management: ComplaintDueDateManagement
) -> None:
    """In the transaction of the priority change: the two are saved together or not at all."""
    subscriptions.subscribe_in_transaction(
        ComplaintPriorityLevelAssigned, complaint_due_date_management.apply_priority_level_days
    )
