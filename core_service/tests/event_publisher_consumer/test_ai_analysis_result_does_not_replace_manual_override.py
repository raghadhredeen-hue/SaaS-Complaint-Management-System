"""The priority half of this planned test (ADR-016). The department half belongs to FR-12."""

from uuid import uuid4

from core_service.complaint_lifecycle.complaint_domain_events import ComplaintPriorityLevelAssigned
from core_service.complaint_lifecycle.complaint_enums import PriorityAssignmentState

TENANT_ADMIN_ID = uuid4()


def test_late_ai_result_does_not_replace_a_level_chosen_by_a_person(
    priority_assignment, complaints, level_id_named, dispatched_events
) -> None:
    complaint = complaints.add_complaint()
    priority_assignment.assign_manually(complaint.complaint_id, level_id_named("Low"), TENANT_ADMIN_ID)

    applied = priority_assignment.assign_from_ai_analysis(
        complaint.complaint_id, level_id_named("High"), priority_assessment_failed=False
    )

    assert applied is False
    assert complaint.priority_level_id == level_id_named("Low")
    assert complaint.priority_assignment_state is PriorityAssignmentState.ASSIGNED_MANUALLY
    assert dispatched_events == [  # the ignored result is not announced
        ComplaintPriorityLevelAssigned(
            complaint.complaint_id, level_id_named("Low"), PriorityAssignmentState.ASSIGNED_MANUALLY, TENANT_ADMIN_ID
        ),
    ]


def test_ai_result_sets_the_level_it_chose(priority_assignment, complaints, level_id_named, dispatched_events) -> None:
    complaint = complaints.add_complaint()

    priority_assignment.assign_from_ai_analysis(
        complaint.complaint_id, level_id_named("High"), priority_assessment_failed=False
    )

    assert complaint.priority_level_id == level_id_named("High")
    assert complaint.priority_assignment_state is PriorityAssignmentState.ASSIGNED_BY_AI
    assert dispatched_events == [  # no account: the system set it
        ComplaintPriorityLevelAssigned(
            complaint.complaint_id, level_id_named("High"), PriorityAssignmentState.ASSIGNED_BY_AI, None
        ),
    ]


def test_failed_assessment_is_flagged_for_review(priority_assignment, complaints, level_id_named) -> None:
    complaint = complaints.add_complaint()

    priority_assignment.assign_from_ai_analysis(
        complaint.complaint_id, level_id_named("Medium"), priority_assessment_failed=True
    )

    assert complaint.priority_assignment_state is PriorityAssignmentState.DEFAULTED_NEEDS_REVIEW


def test_unknown_level_in_a_result_falls_back_instead_of_breaking_the_foreign_key(
    priority_assignment, complaints, level_id_named
) -> None:
    complaint = complaints.add_complaint()

    priority_assignment.assign_from_ai_analysis(complaint.complaint_id, uuid4(), priority_assessment_failed=False)

    assert complaint.priority_level_id == level_id_named("Medium")
    assert complaint.priority_assignment_state is PriorityAssignmentState.DEFAULTED_NEEDS_REVIEW


def test_real_result_replaces_an_overdue_fallback(priority_assignment, complaints, level_id_named) -> None:
    complaint = complaints.add_complaint()
    priority_assignment.assign_fallback_for_overdue_analysis(complaint.complaint_id)

    priority_assignment.assign_from_ai_analysis(
        complaint.complaint_id, level_id_named("High"), priority_assessment_failed=False
    )

    assert complaint.priority_level_id == level_id_named("High")
    assert complaint.priority_assignment_state is PriorityAssignmentState.ASSIGNED_BY_AI
