from core_service.complaint_lifecycle.complaint_enums import PriorityAssignmentState
from core_service.tenant_setup.priority_level_editing import PriorityLevelEditor
from core_service.tenant_setup.priority_level_set_validation import PriorityLevelSetValidator


def test_overdue_complaint_gets_the_tenant_fallback_level_and_a_review_flag(
    priority_assignment, complaints, level_id_named
) -> None:
    complaint = complaints.add_complaint()

    assert priority_assignment.assign_fallback_for_overdue_analysis(complaint.complaint_id) is True

    assert complaint.priority_level_id == level_id_named("Medium")
    assert complaint.priority_assignment_state is PriorityAssignmentState.DEFAULTED_NEEDS_REVIEW


def test_fallback_follows_the_level_the_tenant_admin_chose(
    priority_assignment, complaints, priority_levels, level_id_named
) -> None:
    PriorityLevelEditor(priority_levels, PriorityLevelSetValidator()).revise_priority_level(
        level_id_named("Low"), dict(is_fallback_when_assessment_fails=True)
    )
    complaint = complaints.add_complaint()

    priority_assignment.assign_fallback_for_overdue_analysis(complaint.complaint_id)

    assert complaint.priority_level_id == level_id_named("Low")


def test_overdue_fallback_does_nothing_when_a_result_already_arrived(
    priority_assignment, complaints, level_id_named
) -> None:
    complaint = complaints.add_complaint(
        priority_assignment_state=PriorityAssignmentState.ASSIGNED_BY_AI, priority_level_id=level_id_named("High")
    )

    assert priority_assignment.assign_fallback_for_overdue_analysis(complaint.complaint_id) is False
    assert complaint.priority_level_id == level_id_named("High")
