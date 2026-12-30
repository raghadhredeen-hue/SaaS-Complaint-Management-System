import pytest

from core_service.complaint_lifecycle.complaint_domain_errors import (
    ComplaintResolutionRequiredForResolvedStatus,
    ComplaintStatusTransitionNotAllowed,
)
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus as Status


def test_the_plain_status_transition_cannot_resolve_a_complaint(recorder, complaints, employee_id) -> None:
    complaint = complaints.add_complaint(status=Status.IN_PROGRESS)

    with pytest.raises(ComplaintResolutionRequiredForResolvedStatus):
        recorder.record_transition(complaint.complaint_id, Status.RESOLVED, employee_id)

    assert complaint.status is Status.IN_PROGRESS


def test_documented_resolution_resolves_the_complaint_and_keeps_the_summary(
    resolution, complaints, status_transition_repository, employee_id
) -> None:
    complaint = complaints.add_complaint(status=Status.IN_PROGRESS)

    transition = resolution.resolve_complaint(complaint.complaint_id, "  استُبدل الجهاز  ", employee_id)

    assert transition.new_status is Status.RESOLVED
    assert complaint.status is Status.RESOLVED
    assert complaint.resolution_summary == "استُبدل الجهاز"
    assert status_transition_repository.list_transitions_of_complaint(complaint.complaint_id) == [transition]


def test_a_complaint_not_in_progress_cannot_be_resolved_and_keeps_no_summary(resolution, complaints, employee_id) -> None:
    complaint = complaints.add_complaint(status=Status.NEW)

    with pytest.raises(ComplaintStatusTransitionNotAllowed):
        resolution.resolve_complaint(complaint.complaint_id, "حل", employee_id)

    assert complaint.resolution_summary is None
