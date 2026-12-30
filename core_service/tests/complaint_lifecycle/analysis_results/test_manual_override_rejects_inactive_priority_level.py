from decimal import Decimal
from uuid import uuid4

import pytest

from core_service.complaint_lifecycle.complaint_domain_errors import (
    ComplaintNotFound,
    ComplaintPriorityLevelNotAssignable,
)
from core_service.complaint_lifecycle.complaint_enums import PriorityAssignmentState
from core_service.tenant_setup.priority_level_editing import PriorityLevelEditor
from core_service.tenant_setup.priority_level_set_validation import PriorityLevelSetValidator

TENANT_ADMIN_ID = uuid4()


def test_a_person_can_choose_any_active_level(priority_assignment, complaints, level_id_named) -> None:
    complaint = complaints.add_complaint()

    priority_assignment.assign_manually(complaint.complaint_id, level_id_named("Low"), TENANT_ADMIN_ID)

    assert complaint.priority_level_id == level_id_named("Low")
    assert complaint.priority_assignment_state is PriorityAssignmentState.ASSIGNED_MANUALLY


def test_an_inactive_level_cannot_be_chosen(priority_assignment, complaints, priority_levels) -> None:
    editor = PriorityLevelEditor(priority_levels, PriorityLevelSetValidator())
    saved = editor.define_priority_level(name_ar="حرجة", name_en="Critical", minimum_urgency_score=Decimal("0.90"))
    critical_id = next(level.priority_level_id for level in saved if level.name_en == "Critical")
    editor.revise_priority_level(critical_id, dict(is_active=False))
    complaint = complaints.add_complaint()

    with pytest.raises(ComplaintPriorityLevelNotAssignable):
        priority_assignment.assign_manually(complaint.complaint_id, critical_id, TENANT_ADMIN_ID)
    assert complaint.priority_level_id is None


def test_a_level_from_nowhere_cannot_be_chosen(priority_assignment, complaints) -> None:
    complaint = complaints.add_complaint()

    with pytest.raises(ComplaintPriorityLevelNotAssignable):
        priority_assignment.assign_manually(complaint.complaint_id, uuid4(), TENANT_ADMIN_ID)


def test_choosing_a_level_for_a_missing_complaint_is_refused(priority_assignment, level_id_named) -> None:
    with pytest.raises(ComplaintNotFound):
        priority_assignment.assign_manually(uuid4(), level_id_named("High"), TENANT_ADMIN_ID)
