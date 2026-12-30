from datetime import UTC, datetime

import pytest

from core_service.complaint_lifecycle.complaint_domain_errors import (
    ComplaintNotFound,
    ComplaintStatusTransitionNotAllowed,
)
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus as Status


def test_transition_records_previous_status_new_status_who_and_when(
    recorder, complaints, status_transition_repository, recorded_events, employee_id
) -> None:
    complaint = complaints.add_complaint()

    recorder.record_transition(complaint.complaint_id, Status.IN_PROGRESS, employee_id)

    [transition] = status_transition_repository.list_transitions_of_complaint(complaint.complaint_id)
    assert (transition.previous_status, transition.new_status) == (Status.NEW, Status.IN_PROGRESS)
    assert transition.changed_by_account_id == employee_id
    assert transition.changed_at == datetime(2026, 11, 13, 9, 0, tzinfo=UTC)
    assert transition.transition_reason is None
    assert complaint.status is Status.IN_PROGRESS
    [event] = recorded_events
    assert (event.complaint_status_transition_id, event.new_status) == (
        transition.complaint_status_transition_id, Status.IN_PROGRESS,
    )


def test_reason_is_stored_without_surrounding_spaces(recorder, complaints, status_transition_repository, employee_id) -> None:
    complaint = complaints.add_complaint(status=Status.RESOLVED)

    recorder.record_transition(complaint.complaint_id, Status.IN_PROGRESS, employee_id, "  المشكلة عادت  ")

    assert status_transition_repository.list_transitions_of_complaint(complaint.complaint_id)[0].transition_reason == "المشكلة عادت"


def test_refused_transition_leaves_no_trace(recorder, complaints, status_transition_repository, recorded_events, employee_id) -> None:
    complaint = complaints.add_complaint()

    with pytest.raises(ComplaintStatusTransitionNotAllowed):
        recorder.record_transition(complaint.complaint_id, Status.RESOLVED, employee_id)

    assert status_transition_repository.list_transitions_of_complaint(complaint.complaint_id) == []
    assert complaint.status is Status.NEW
    assert recorded_events == []


def test_transition_of_a_missing_complaint_is_refused(recorder, employee_id) -> None:
    from uuid import uuid4

    with pytest.raises(ComplaintNotFound):
        recorder.record_transition(uuid4(), Status.IN_PROGRESS, employee_id)


def test_whole_lifecycle_is_one_chain_of_status_transitions(
    recorder, resolution, complaints, status_transition_repository, employee_id
) -> None:
    complaint = complaints.add_complaint()
    recorder.record_registration(complaint.complaint_id, complaint.customer_account_id)
    recorder.record_transition(complaint.complaint_id, Status.IN_PROGRESS, employee_id)
    resolution.resolve_complaint(complaint.complaint_id, "استُبدل الجهاز", employee_id)
    recorder.record_transition(complaint.complaint_id, Status.IN_PROGRESS, employee_id, "الجهاز الجديد معطل أيضًا")
    resolution.resolve_complaint(complaint.complaint_id, "أُعيد المبلغ", employee_id)
    recorder.record_transition(complaint.complaint_id, Status.CLOSED, employee_id)

    transitions = status_transition_repository.list_transitions_of_complaint(complaint.complaint_id)

    assert [(item.previous_status, item.new_status) for item in transitions] == [
        (None, Status.NEW),
        (Status.NEW, Status.IN_PROGRESS),
        (Status.IN_PROGRESS, Status.RESOLVED),
        (Status.RESOLVED, Status.IN_PROGRESS),
        (Status.IN_PROGRESS, Status.RESOLVED),
        (Status.RESOLVED, Status.CLOSED),
    ]
    assert all(later.previous_status is earlier.new_status for earlier, later in zip(transitions, transitions[1:]))
    assert complaint.status is transitions[-1].new_status
