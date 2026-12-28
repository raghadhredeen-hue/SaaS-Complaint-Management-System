from decimal import Decimal
from uuid import uuid4

import pytest

from core_service.tenant_setup.priority_level import order_by_urgency
from core_service.tenant_setup.priority_level_editing import PriorityLevelEditor
from core_service.tenant_setup.priority_level_set_validation import PriorityLevelSetValidator
from core_service.tenant_setup.tenant_setup_domain_errors import PriorityLevelNotFound, PriorityLevelSetInvalid
from core_service.tests.in_memory_repositories.in_memory_priority_level_repository import InMemoryPriorityLevelRepository


@pytest.fixture
def repository(seeded_priority_levels) -> InMemoryPriorityLevelRepository:
    return InMemoryPriorityLevelRepository(seeded_priority_levels)


@pytest.fixture
def editor(repository) -> PriorityLevelEditor:
    return PriorityLevelEditor(repository, PriorityLevelSetValidator())


def _id_of(repository: InMemoryPriorityLevelRepository, name_en: str):
    return next(level.priority_level_id for level in repository.list_all_priority_levels() if level.name_en == name_en)


def test_new_level_with_the_highest_threshold_becomes_the_most_urgent(editor, repository) -> None:
    saved = editor.define_priority_level(name_ar="حرجة", name_en="Critical", minimum_urgency_score=Decimal("0.90"))

    assert [level.name_en for level in order_by_urgency(saved)] == ["Critical", "High", "Medium", "Low"]
    assert [level.name_en for level in repository.list_active_priority_levels()] == [
        "Critical", "High", "Medium", "Low",
    ]


def test_editor_locks_the_set_before_reading_it(editor, repository) -> None:
    editor.define_priority_level(name_ar="حرجة", name_en="Critical", minimum_urgency_score=Decimal("0.90"))

    assert repository.editing_lock_count == 1


def test_invalid_set_is_not_saved(editor, repository) -> None:
    with pytest.raises(PriorityLevelSetInvalid) as raised:
        editor.define_priority_level(name_ar="مكررة", name_en="Duplicate", minimum_urgency_score=Decimal("0.40"))

    assert raised.value.reason_code == "urgency_score_coverage"
    assert repository.save_count == 0
    assert len(repository.list_active_priority_levels()) == 3


def test_a_sixth_active_level_is_refused(editor) -> None:
    for name, score in (("Critical", "0.90"), ("Urgent", "0.80")):
        editor.define_priority_level(name_ar=name, name_en=name, minimum_urgency_score=Decimal(score))

    with pytest.raises(PriorityLevelSetInvalid) as raised:
        editor.define_priority_level(name_ar="س", name_en="Sixth", minimum_urgency_score=Decimal("0.20"))
    assert raised.value.reason_code == "active_level_count"


def test_choosing_a_new_fallback_moves_the_flag(editor, repository) -> None:
    editor.revise_priority_level(
        _id_of(repository, "Low"), dict(is_fallback_when_assessment_fails=True)
    )

    assert repository.get_fallback_priority_level().name_en == "Low"
    medium = repository.find_priority_level(_id_of(repository, "Medium"))
    assert medium.is_fallback_when_assessment_fails is False


def test_lowering_a_threshold_changes_the_urgency_order(editor, repository) -> None:
    editor.revise_priority_level(
        _id_of(repository, "High"), dict(minimum_urgency_score=Decimal("0.30"))
    )

    assert [level.name_en for level in repository.list_active_priority_levels()] == ["Medium", "High", "Low"]


def test_only_the_fields_sent_are_changed(editor, repository) -> None:
    high_id = _id_of(repository, "High")

    editor.revise_priority_level(high_id, dict(trigger_keywords=["  حريق ", "حريق", ""]))

    high = repository.find_priority_level(high_id)
    assert high.trigger_keywords == ("حريق",)
    assert (high.name_en, high.minimum_urgency_score) == ("High", Decimal("0.70"))


def test_revising_an_unknown_level_is_refused(editor) -> None:
    with pytest.raises(PriorityLevelNotFound):
        editor.revise_priority_level(uuid4(), dict(name_en="Nothing"))


def test_reactivated_level_rejoins_the_urgency_order(editor, repository) -> None:
    editor.define_priority_level(name_ar="حرجة", name_en="Critical", minimum_urgency_score=Decimal("0.90"))
    critical_id = _id_of(repository, "Critical")
    editor.revise_priority_level(critical_id, dict(is_active=False))
    assert "Critical" not in [level.name_en for level in repository.list_active_priority_levels()]

    editor.revise_priority_level(critical_id, dict(is_active=True))

    assert repository.list_active_priority_levels()[0].name_en == "Critical"
