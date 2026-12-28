from uuid import uuid4

import pytest

from ai_microservice.priority_assessment.priority_level_selection import PriorityLevelSelector
from ai_microservice.priority_assessment.priority_level_selection_rule_protocol import PriorityAssessmentInput


def test_no_score_and_no_keyword_gives_the_fallback_level_marked_failed(
    priority_level_selector, assessment_input_for, four_tenant_levels
) -> None:
    selection = priority_level_selector.select_priority_level(assessment_input_for("الخدمة متأخرة", urgency_score=None))

    assert selection.priority_level_id == four_tenant_levels["medium"].priority_level_id
    assert selection.priority_assessment_failed is True


def test_a_failing_rule_gives_the_fallback_level_instead_of_an_error(assessment_input_for, four_tenant_levels) -> None:
    class BrokenRule:
        def select_priority_level(self, assessment_input):
            raise RuntimeError("lexicon not loaded")

    selection = PriorityLevelSelector([BrokenRule()]).select_priority_level(assessment_input_for("أي نص", urgency_score=0.8))

    assert selection.priority_level_id == four_tenant_levels["medium"].priority_level_id
    assert selection.priority_assessment_failed is True


def test_the_fallback_is_whichever_level_the_tenant_chose(four_tenant_levels) -> None:
    levels = tuple(
        level.model_copy(update={"is_fallback_when_assessment_fails": name == "low"})
        for name, level in four_tenant_levels.items()
    )

    selection = PriorityLevelSelector([]).select_priority_level(PriorityAssessmentInput("نص", None, levels))

    assert selection.priority_level_id == four_tenant_levels["low"].priority_level_id


def test_a_snapshot_without_fallback_is_a_contract_error() -> None:
    from message_broker import PriorityLevelSnapshot

    levels = (PriorityLevelSnapshot(priority_level_id=uuid4(), urgency_rank=1, minimum_urgency_score=0.0),)

    with pytest.raises(ValueError):
        PriorityLevelSelector([]).select_priority_level(PriorityAssessmentInput("نص", 0.5, levels))
