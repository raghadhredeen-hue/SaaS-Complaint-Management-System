import pytest


def test_keyword_forces_its_level_even_with_a_low_score(
    priority_level_selector, assessment_input_for, four_tenant_levels
) -> None:
    selection = priority_level_selector.select_priority_level(assessment_input_for("يوجد تسرب غاز في المبنى", urgency_score=0.1))

    assert selection.priority_level_id == four_tenant_levels["critical"].priority_level_id


def test_most_urgent_level_wins_when_keywords_of_two_levels_appear(
    priority_level_selector, assessment_input_for, four_tenant_levels
) -> None:
    selection = priority_level_selector.select_priority_level(assessment_input_for("إصابة عامل بسبب حريق", urgency_score=0.1))

    assert selection.priority_level_id == four_tenant_levels["critical"].priority_level_id


def test_keyword_and_text_are_matched_after_the_same_normalization(
    priority_level_selector, assessment_input_for, four_tenant_levels
) -> None:
    selection = priority_level_selector.select_priority_level(assessment_input_for("حدثت اصابه اثناء التركيب", urgency_score=0.1))

    assert selection.priority_level_id == four_tenant_levels["high"].priority_level_id


@pytest.mark.parametrize("text", ["اندلع الحريق ليلًا", "تضرر المحل بالحريق", "وحريق آخر"])
def test_keyword_matches_after_arabic_proclitics(
    priority_level_selector, assessment_input_for, four_tenant_levels, text
) -> None:
    selection = priority_level_selector.select_priority_level(assessment_input_for(text, urgency_score=0.1))

    assert selection.priority_level_id == four_tenant_levels["critical"].priority_level_id


def test_keyword_inside_another_word_does_not_match(priority_level_selector, assessment_input_for, four_tenant_levels) -> None:
    selection = priority_level_selector.select_priority_level(assessment_input_for("الحريقة المزعومة غير موجودة", urgency_score=0.1))

    assert selection.priority_level_id == four_tenant_levels["low"].priority_level_id
