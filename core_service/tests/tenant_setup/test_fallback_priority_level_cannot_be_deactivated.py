import pytest

from core_service.tenant_setup.priority_level_editing import PriorityLevelEditor
from core_service.tenant_setup.priority_level_set_validation import PriorityLevelSetValidator
from core_service.tenant_setup.tenant_setup_domain_errors import PriorityLevelSetInvalid
from core_service.tests.in_memory_repositories.in_memory_priority_level_repository import InMemoryPriorityLevelRepository


def _id_of(repository, name_en: str):
    return next(level.priority_level_id for level in repository.list_all_priority_levels() if level.name_en == name_en)


def test_deactivating_the_fallback_level_is_refused(seeded_priority_levels) -> None:
    repository = InMemoryPriorityLevelRepository(seeded_priority_levels)
    editor = PriorityLevelEditor(repository, PriorityLevelSetValidator())

    with pytest.raises(PriorityLevelSetInvalid) as raised:
        editor.revise_priority_level(_id_of(repository, "Medium"), dict(is_active=False))

    assert raised.value.reason_code == "fallback_level_count"
    assert repository.get_fallback_priority_level().name_en == "Medium"


def test_the_old_fallback_can_be_deactivated_after_another_level_takes_the_role(seeded_priority_levels) -> None:
    repository = InMemoryPriorityLevelRepository(seeded_priority_levels)
    editor = PriorityLevelEditor(repository, PriorityLevelSetValidator())
    editor.revise_priority_level(_id_of(repository, "Low"), dict(is_fallback_when_assessment_fails=True))

    editor.revise_priority_level(_id_of(repository, "Medium"), dict(is_active=False))

    assert [level.name_en for level in repository.list_active_priority_levels()] == ["High", "Low"]
    assert repository.get_fallback_priority_level().name_en == "Low"
