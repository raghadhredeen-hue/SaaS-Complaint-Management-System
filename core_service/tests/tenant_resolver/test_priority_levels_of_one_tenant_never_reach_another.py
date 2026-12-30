"""Priority levels are isolated per tenant (ADR-001, ADR-016).

Runs on the tenant databases provisioned for the test session (TEST_POSTGRESQL_ADMIN_URL).
"""

from decimal import Decimal

import pytest

pytestmark = pytest.mark.requires_tenant_database


def test_level_defined_in_one_tenant_is_invisible_to_every_other_tenant(isolated_tenant_database_sessions) -> None:
    if len(isolated_tenant_database_sessions) < 2:
        pytest.skip("Needs at least two tenant databases.")
    from core_service.tenant_setup.priority_level_editing import PriorityLevelEditor
    from core_service.repositories.tenant_setup.priority_level_repository import SqlAlchemyPriorityLevelRepository
    from core_service.tenant_setup.priority_level_set_validation import PriorityLevelSetValidator

    first_tenant_session, *other_tenant_sessions = isolated_tenant_database_sessions
    editor = PriorityLevelEditor(SqlAlchemyPriorityLevelRepository(first_tenant_session), PriorityLevelSetValidator())
    saved = editor.define_priority_level(name_ar="حرجة", name_en="Critical", minimum_urgency_score=Decimal("0.90"))
    critical_id = next(level.priority_level_id for level in saved if level.name_en == "Critical")

    for other_session in other_tenant_sessions:
        other_reader = SqlAlchemyPriorityLevelRepository(other_session)
        assert other_reader.find_priority_level(critical_id) is None
        assert "Critical" not in {level.name_en for level in other_reader.list_all_priority_levels()}
