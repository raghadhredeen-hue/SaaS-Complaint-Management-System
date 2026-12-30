"""`PriorityLevelEditor` end to end on PostgreSQL (ADR-016).

The exclusion constraints are DEFERRABLE and checked at commit. The tests roll
back, so each one forces the check with `SET CONSTRAINTS ALL IMMEDIATE` before
looking at the result.
"""

from decimal import Decimal

import pytest

pytestmark = pytest.mark.requires_tenant_database


@pytest.fixture
def editor(tenant_database_session):
    from core_service.tenant_setup.priority_level_editing import PriorityLevelEditor
    from core_service.repositories.tenant_setup.priority_level_repository import SqlAlchemyPriorityLevelRepository
    from core_service.tenant_setup.priority_level_set_validation import PriorityLevelSetValidator

    return PriorityLevelEditor(SqlAlchemyPriorityLevelRepository(tenant_database_session), PriorityLevelSetValidator())


def _check_deferred_constraints_now(session) -> None:
    from sqlalchemy import text

    session.execute(text("SET CONSTRAINTS ALL IMMEDIATE"))


def _id_named(session, name_en: str):
    from sqlalchemy import text

    return session.execute(
        text("SELECT priority_level_id FROM priority_levels WHERE name_en = :name"), {"name": name_en}
    ).scalar_one()


def test_moving_the_fallback_passes_the_database_constraints(tenant_database_session, editor) -> None:
    from core_service.repositories.tenant_setup.priority_level_repository import SqlAlchemyPriorityLevelRepository

    editor.revise_priority_level(
        _id_named(tenant_database_session, "Low"), dict(is_fallback_when_assessment_fails=True)
    )
    _check_deferred_constraints_now(tenant_database_session)

    assert SqlAlchemyPriorityLevelRepository(tenant_database_session).get_fallback_priority_level().name_en == "Low"


def test_swapping_two_thresholds_in_two_edits_keeps_the_set_valid(tenant_database_session, editor) -> None:
    from core_service.repositories.tenant_setup.priority_level_repository import SqlAlchemyPriorityLevelRepository

    editor.revise_priority_level(
        _id_named(tenant_database_session, "High"), dict(minimum_urgency_score=Decimal("0.30"))
    )
    _check_deferred_constraints_now(tenant_database_session)

    names = [level.name_en for level in SqlAlchemyPriorityLevelRepository(tenant_database_session).list_active_priority_levels()]
    assert names == ["Medium", "High", "Low"]


def test_a_second_editor_waits_for_the_first(tenant_database_session, editor) -> None:
    from sqlalchemy import create_engine, text
    from sqlalchemy.exc import OperationalError

    editor.define_priority_level(name_ar="حرجة", name_en="Critical", minimum_urgency_score=Decimal("0.90"))

    other_engine = create_engine(tenant_database_session.get_bind().engine.url)
    try:
        with other_engine.connect() as other_connection, pytest.raises(OperationalError, match="could not obtain lock"):
            other_connection.execute(text("LOCK TABLE priority_levels IN SHARE ROW EXCLUSIVE MODE NOWAIT"))
    finally:
        other_engine.dispose()
