"""The Connection Pooler keeps one engine per tenant database and disposes the one idle the longest."""

from dataclasses import dataclass

import pytest
from sqlalchemy import text

from connection_pooler import ConnectionPooler


@dataclass(frozen=True)
class Tenant:
    database_name: str


def test_each_tenant_gets_a_session_on_its_own_database_and_the_idle_engine_goes_first(tmp_path) -> None:
    pooler = ConnectionPooler(f"sqlite:///{tmp_path}/{{database_name}}.db", maximum_open_engines=2)

    for name in ("tenant_a", "tenant_b", "tenant_a", "tenant_c"):
        with pooler.session_for_tenant(Tenant(name)) as session:
            session.execute(text("CREATE TABLE IF NOT EXISTS marker (name TEXT)"))
            session.execute(text("INSERT INTO marker VALUES (:name)"), {"name": name})
            session.commit()

    assert pooler.open_engine_count() == 2  # tenant_b, idle the longest, was disposed
    assert sorted(path.stem for path in tmp_path.glob("*.db")) == ["tenant_a", "tenant_b", "tenant_c"]
    with pooler.session_for_tenant(Tenant("tenant_a")) as session:
        assert session.execute(text("SELECT count(*) FROM marker")).scalar_one() == 2
    pooler.dispose_every_engine()
    assert pooler.open_engine_count() == 0


def test_the_template_must_name_the_database() -> None:
    with pytest.raises(ValueError):
        ConnectionPooler("sqlite:///one.db", maximum_open_engines=1)
