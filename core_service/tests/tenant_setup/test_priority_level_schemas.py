import json
from dataclasses import replace
from decimal import Decimal

import pytest
from pydantic import ValidationError

from core_service.tenant_setup.tenant_setup_schemas import (
    PriorityLevelDefinitionRequest,
    ranked_priority_level_responses,
)


def test_trigger_keywords_are_trimmed_and_deduplicated_in_the_admins_order() -> None:
    request = PriorityLevelDefinitionRequest(
        name_ar=" عالية ", name_en="High", minimum_urgency_score=Decimal("0.7"),
        trigger_keywords=["تسرب   غاز", "حريق", "تسرب غاز", "  "],
    )

    assert request.trigger_keywords == ["تسرب غاز", "حريق"]
    assert request.name_ar == "عالية"


@pytest.mark.parametrize("score", ["-0.1", "1.01", "0.555"])
def test_threshold_outside_zero_to_one_or_with_three_decimals_is_rejected(score: str) -> None:
    with pytest.raises(ValidationError):
        PriorityLevelDefinitionRequest(name_ar="س", name_en="X", minimum_urgency_score=Decimal(score))


def test_the_client_cannot_send_an_urgency_rank() -> None:
    with pytest.raises(ValidationError):
        PriorityLevelDefinitionRequest(name_ar="س", name_en="X", minimum_urgency_score=Decimal("0.5"), urgency_rank=1)


def test_responses_rank_active_levels_and_list_inactive_ones_last(seeded_priority_levels) -> None:
    high, medium, low = seeded_priority_levels
    responses = ranked_priority_level_responses([low, replace(high, is_active=False), medium])

    assert [(response.name_en, response.urgency_rank) for response in responses] == [
        ("Medium", 1), ("Low", 2), ("High", None),
    ]


def test_threshold_is_sent_to_the_frontend_as_a_number(seeded_priority_levels) -> None:
    payload = json.loads(ranked_priority_level_responses(seeded_priority_levels)[0].model_dump_json())

    assert payload["minimum_urgency_score"] == 0.7
