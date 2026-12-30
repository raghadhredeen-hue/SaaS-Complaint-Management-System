import pytest


@pytest.mark.parametrize(
    ("urgency_score", "expected_level"),
    [(0.95, "critical"), (0.9, "critical"), (0.89, "high"), (0.5, "medium"), (0.4, "medium"), (0.1, "low"), (0.0, "low")],
)
def test_score_selects_the_most_urgent_level_whose_minimum_it_reaches(
    priority_level_selector, assessment_input_for, four_tenant_levels, urgency_score, expected_level
) -> None:
    selection = priority_level_selector.select_priority_level(assessment_input_for("الخدمة متأخرة", urgency_score))

    assert selection.priority_level_id == four_tenant_levels[expected_level].priority_level_id
    assert selection.priority_assessment_failed is False
