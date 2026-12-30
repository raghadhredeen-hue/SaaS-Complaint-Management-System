"""D17: the complaint type the customer chose sets its level; tenant keywords still come first, the urgency score after."""

from uuid import uuid4

from ai_microservice.priority_assessment.complaint_type_priority_rule import ComplaintTypePriorityRule


def test_the_level_of_the_chosen_type_wins_over_the_urgency_score(
    priority_level_selector, assessment_input_for, four_tenant_levels
) -> None:
    low = four_tenant_levels["low"].priority_level_id

    selection = priority_level_selector.select_priority_level(
        assessment_input_for("نص عادي", urgency_score=0.95, complaint_type_level=low))

    assert (selection.priority_level_id, selection.priority_assessment_failed) == (low, False)


def test_a_tenant_keyword_still_wins_over_the_type(priority_level_selector, assessment_input_for, four_tenant_levels) -> None:
    selection = priority_level_selector.select_priority_level(assessment_input_for(
        "اندلع حريق في الفرع", urgency_score=0.1, complaint_type_level=four_tenant_levels["low"].priority_level_id))

    assert selection.priority_level_id == four_tenant_levels["critical"].priority_level_id


def test_without_a_type_the_urgency_score_decides_as_before(
    priority_level_selector, assessment_input_for, four_tenant_levels
) -> None:
    selection = priority_level_selector.select_priority_level(assessment_input_for("نص عادي", urgency_score=0.75))

    assert selection.priority_level_id == four_tenant_levels["high"].priority_level_id


def test_a_type_level_that_is_not_an_active_level_of_the_tenant_is_ignored(assessment_input_for, four_tenant_levels) -> None:
    """A level deactivated after the type was set is not in the snapshot: the rule steps aside."""
    rule = ComplaintTypePriorityRule()

    assert rule.select_priority_level(assessment_input_for("نص", 0.2, complaint_type_level=uuid4())) is None
    assert rule.select_priority_level(assessment_input_for("نص", 0.2)) is None
    medium = four_tenant_levels["medium"].priority_level_id
    assert rule.select_priority_level(assessment_input_for("نص", 0.2, complaint_type_level=medium)) == medium
