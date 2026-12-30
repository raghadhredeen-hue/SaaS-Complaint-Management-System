"""Two people acting on the same complaint at once must not fork the chain of status transitions.

The recorder locks the complaint row before reading the current status
(`SELECT ... FOR UPDATE` in PostgreSQL), so the second request waits, then sees
the status the first one left and is checked against it.
"""

import pytest

from core_service.complaint_lifecycle.complaint_domain_errors import ComplaintStatusTransitionNotAllowed
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus as Status


def test_recorder_locks_the_row_before_it_reads_and_changes_the_status(recorder, complaints, employee_id) -> None:
    complaint = complaints.add_complaint()

    recorder.record_transition(complaint.complaint_id, Status.IN_PROGRESS, employee_id)

    assert complaints.calls == ["lock_current_status", "set_current_status"]


def test_second_employee_working_from_a_stale_screen_cannot_resolve_twice(
    resolution, complaints, status_transition_repository, employee_id
) -> None:
    from uuid import uuid4

    other_employee_id = uuid4()
    complaint = complaints.add_complaint(status=Status.IN_PROGRESS)
    resolution.resolve_complaint(complaint.complaint_id, "أُصلح العطل", employee_id)

    with pytest.raises(ComplaintStatusTransitionNotAllowed):
        resolution.resolve_complaint(complaint.complaint_id, "أُصلح العطل أيضًا", other_employee_id)

    resolutions = [
        item for item in status_transition_repository.list_transitions_of_complaint(complaint.complaint_id)
        if item.new_status is Status.RESOLVED
    ]
    assert len(resolutions) == 1
    assert complaint.resolution_summary == "أُصلح العطل"
