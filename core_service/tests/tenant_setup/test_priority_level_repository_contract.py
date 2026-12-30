"""One contract, two implementations (LSP).

The same tests run on `InMemoryPriorityLevelRepository` and on
`SqlAlchemyPriorityLevelRepository`. The SQLAlchemy run needs a migrated tenant
database provisioned for the test session (TEST_POSTGRESQL_ADMIN_URL) and is skipped without it.
"""

from dataclasses import replace
from uuid import uuid4

import pytest

from core_service.repositories.tenant_setup.priority_level_repository_protocols import FallbackPriorityLevelMissing
from core_service.tests.in_memory_repositories.in_memory_priority_level_repository import InMemoryPriorityLevelRepository


@pytest.fixture(params=["in_memory", pytest.param("sqlalchemy", marks=pytest.mark.requires_tenant_database)])
def priority_level_repository(request, seeded_priority_levels):
    if request.param == "in_memory":
        return InMemoryPriorityLevelRepository(seeded_priority_levels)
    tenant_database_session = request.getfixturevalue("tenant_database_session")  # skips without a database
    from core_service.repositories.tenant_setup.priority_level_repository import SqlAlchemyPriorityLevelRepository

    return SqlAlchemyPriorityLevelRepository(tenant_database_session)


def test_active_levels_are_listed_most_urgent_first(priority_level_repository) -> None:
    active_levels = priority_level_repository.list_active_priority_levels()

    scores = [level.minimum_urgency_score for level in active_levels]
    assert scores == sorted(scores, reverse=True)
    assert all(level.is_active for level in active_levels)


def test_the_single_active_fallback_level_is_returned(priority_level_repository) -> None:
    fallback_level = priority_level_repository.get_fallback_priority_level()

    assert fallback_level.is_active and fallback_level.is_fallback_when_assessment_fails
    assert fallback_level in priority_level_repository.list_active_priority_levels()


def test_unknown_level_is_not_found(priority_level_repository) -> None:
    assert priority_level_repository.find_priority_level(uuid4()) is None


def test_saved_change_is_read_back(priority_level_repository) -> None:
    levels = priority_level_repository.lock_priority_levels_for_editing()
    renamed = replace(levels[0], name_en="Critical", trigger_keywords=("حريق",))

    priority_level_repository.save_priority_level_set(
        [renamed if level.priority_level_id == renamed.priority_level_id else level for level in levels]
    )

    stored = priority_level_repository.find_priority_level(renamed.priority_level_id)
    assert stored.name_en == "Critical"
    assert stored.trigger_keywords == ("حريق",)


def test_deactivated_level_leaves_the_active_list_but_stays_in_the_full_list(priority_level_repository) -> None:
    levels = priority_level_repository.lock_priority_levels_for_editing()
    target = next(level for level in levels if level.is_active and not level.is_fallback_when_assessment_fails)

    priority_level_repository.save_priority_level_set(
        [replace(level, is_active=False) if level == target else level for level in levels]
    )

    assert target.priority_level_id not in {
        level.priority_level_id for level in priority_level_repository.list_active_priority_levels()
    }
    assert target.priority_level_id in {
        level.priority_level_id for level in priority_level_repository.list_all_priority_levels()
    }


def test_missing_fallback_is_reported_with_the_contract_error(priority_level_repository) -> None:
    levels = priority_level_repository.lock_priority_levels_for_editing()

    priority_level_repository.save_priority_level_set(
        [replace(level, is_fallback_when_assessment_fails=False) for level in levels]
    )

    with pytest.raises(FallbackPriorityLevelMissing):
        priority_level_repository.get_fallback_priority_level()
