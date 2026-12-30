from uuid import uuid4

import pytest
from message_broker import PriorityLevelSnapshot

from ai_microservice.complaint_analysis_pipeline import build_priority_level_selector
from ai_microservice.priority_assessment.priority_level_selection_rule_protocol import PriorityAssessmentInput


def stand_in_arabic_normalizer(text: str) -> str:
    """Stands in for the FR-11 normalizer in these tests: alef forms, taa marbuta, spaces."""
    for variant in "أإآ":
        text = text.replace(variant, "ا")
    return " ".join(text.replace("ة", "ه").split())


@pytest.fixture
def four_tenant_levels() -> dict[str, PriorityLevelSnapshot]:
    """A tenant that added a "Critical" level above the three defaults."""
    return {
        "critical": PriorityLevelSnapshot(
            priority_level_id=uuid4(), urgency_rank=1, minimum_urgency_score=0.9,
            trigger_keywords=("تسرب غاز", "حريق"),
        ),
        "high": PriorityLevelSnapshot(
            priority_level_id=uuid4(), urgency_rank=2, minimum_urgency_score=0.7, trigger_keywords=("إصابة",),
        ),
        "medium": PriorityLevelSnapshot(
            priority_level_id=uuid4(), urgency_rank=3, minimum_urgency_score=0.4,
            is_fallback_when_assessment_fails=True,
        ),
        "low": PriorityLevelSnapshot(priority_level_id=uuid4(), urgency_rank=4, minimum_urgency_score=0.0),
    }


@pytest.fixture
def assessment_input_for(four_tenant_levels):
    def build(text: str, urgency_score: float | None, complaint_type_level=None) -> PriorityAssessmentInput:
        # Shuffled on purpose: rules must not rely on the order of the snapshot.
        levels = (four_tenant_levels["low"], four_tenant_levels["critical"],
                  four_tenant_levels["medium"], four_tenant_levels["high"])
        return PriorityAssessmentInput(
            stand_in_arabic_normalizer(text), urgency_score, levels,
            complaint_type_priority_level_id=complaint_type_level,
        )

    return build


@pytest.fixture
def priority_level_selector():
    return build_priority_level_selector(stand_in_arabic_normalizer)
