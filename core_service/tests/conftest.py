import pytest

from core_service.tenant_setup.priority_level import PriorityLevel, default_priority_levels

pytest_plugins = ["core_service.tests.database_fixtures.isolated_tenant_databases"]


@pytest.fixture
def seeded_priority_levels() -> list[PriorityLevel]:
    """The levels every tenant starts with: the same definition provisioning seeds."""
    return default_priority_levels()
