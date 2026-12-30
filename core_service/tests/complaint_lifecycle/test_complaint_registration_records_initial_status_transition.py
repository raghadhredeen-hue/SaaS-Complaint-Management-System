from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus


def test_registration_is_the_first_status_transition(recorder, complaints, status_transition_repository, recorded_events) -> None:
    complaint = complaints.add_complaint()

    recorder.record_registration(complaint.complaint_id, complaint.customer_account_id)

    [transition] = status_transition_repository.list_transitions_of_complaint(complaint.complaint_id)
    assert transition.previous_status is None
    assert transition.new_status is ComplaintStatus.NEW
    assert transition.changed_by_account_id == complaint.customer_account_id
    assert recorded_events[0].previous_status is None


def test_registration_does_not_touch_the_current_status(recorder, complaints) -> None:
    complaint = complaints.add_complaint()

    recorder.record_registration(complaint.complaint_id, complaint.customer_account_id)

    assert complaints.calls == []
    assert complaint.status is ComplaintStatus.NEW
