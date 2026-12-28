"""Every selection rule keeps the same contract (LSP): a level of this tenant, or None, and no error for "not applicable"."""

import pytest

from ai_microservice.priority_assessment.complaint_type_priority_rule import ComplaintTypePriorityRule
from ai_microservice.priority_assessment.trigger_keyword_priority_rule import TriggerKeywordPriorityRule
from ai_microservice.priority_assessment.urgency_score_threshold_priority_rule import (
    UrgencyScoreThresholdPriorityRule,
)
from ai_microservice.tests.priority_assessment.conftest import stand_in_arabic_normalizer

EVERY_RULE = [
    pytest.param(TriggerKeywordPriorityRule(stand_in_arabic_normalizer), id="trigger_keyword"),
    pytest.param(ComplaintTypePriorityRule(), id="complaint_type"),
    pytest.param(UrgencyScoreThresholdPriorityRule(), id="urgency_score_threshold"),
]

INPUTS = [
    ("اندلع حريق في المستودع", 0.2),
    ("تأخر الطلب أسبوعا", 0.55),
    ("", None),
    ("نص بلا كلمات مفروضة", None),
    ("نص عادي", 1.0),
    ("نص عادي", 0.0),
]


@pytest.mark.parametrize("rule", EVERY_RULE)
@pytest.mark.parametrize(("text", "urgency_score"), INPUTS)
def test_rule_returns_one_of_the_tenant_levels_or_none(rule, assessment_input_for, text, urgency_score) -> None:
    assessment_input = assessment_input_for(text, urgency_score)

    chosen = rule.select_priority_level(assessment_input)

    tenant_level_ids = {level.priority_level_id for level in assessment_input.tenant_priority_levels}
    assert chosen is None or chosen in tenant_level_ids
