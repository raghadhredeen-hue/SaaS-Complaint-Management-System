"""A closed complaint reopened while its employee is inactive comes back unassigned (FR-06, FR-29).

The employee was deactivated after the complaint closed (deactivation is refused while a complaint that is not
closed is assigned). When the complaint is reopened (CLOSED → IN_PROGRESS), it waits for the tenant admin to
assign it again. This reacts to `ComplaintStatusTransitionRecorded`, so the status recorder is not changed (OCP).
"""

from uuid import UUID

from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityFactsReader
from core_service.complaint_lifecycle.complaint_domain_events import (
    ComplaintStatusTransitionRecorded,
    ComplaintUnassignedFromInactiveEmployee,
)
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
    FollowUpEventDispatch,
)
from core_service.repositories.authentication.user_account_repository_protocols import ActiveUserAccountReader
from core_service.repositories.complaint_lifecycle.complaint_record_repository_protocols import (
    ComplaintUnassignmentWriter,
)


class ReopenedComplaintUnassignment:
    def __init__(
        self,
        complaint_record_reader: ComplaintVisibilityFactsReader,
        active_user_account_reader: ActiveUserAccountReader,
        assignment_writer: ComplaintUnassignmentWriter,
        follow_up_dispatch: FollowUpEventDispatch | DomainEventDispatcher,
    ) -> None:
        self._complaint_reader = complaint_record_reader
        self._active_accounts = active_user_account_reader
        self._assignment_writer = assignment_writer
        self._follow_up_dispatch = follow_up_dispatch

    def unassign_if_the_employee_is_inactive(self, recorded: ComplaintStatusTransitionRecorded) -> None:
        if (recorded.previous_status, recorded.new_status) != (ComplaintStatus.CLOSED, ComplaintStatus.IN_PROGRESS):
            return
        facts = self._complaint_reader.find_complaint_visibility_facts(recorded.complaint_id)
        employee_account_id: UUID | None = facts.assigned_employee_account_id if facts is not None else None
        if employee_account_id is None or self._active_accounts.find_active_user_account(employee_account_id) is not None:
            return
        self._assignment_writer.unassign_employee(recorded.complaint_id)
        self._follow_up_dispatch.dispatch(
            ComplaintUnassignedFromInactiveEmployee(
                recorded.complaint_id, employee_account_id, recorded.changed_by_account_id
            )
        )


def subscribe_reopened_complaint_unassignment(
    subscriptions: DomainEventSubscriptions, reopened_complaint_unassignment: ReopenedComplaintUnassignment
) -> None:
    """In the transaction of the reopening: the two are saved together or not at all."""
    subscriptions.subscribe_in_transaction(
        ComplaintStatusTransitionRecorded, reopened_complaint_unassignment.unassign_if_the_employee_is_inactive
    )
