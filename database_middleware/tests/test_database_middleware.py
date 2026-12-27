"""The Database Middleware commits the unit of work, then runs what waited for the commit; on failure it rolls back."""

from dataclasses import dataclass

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from connection_pooler import ConnectionPooler
from database_middleware import tenant_database_session_dependency, tenant_unit_of_work


@dataclass(frozen=True)
class Tenant:
    database_name: str


class RecordingDispatcher:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def run_after_commit_subscribers(self) -> None:
        self.calls.append("after commit")

    def discard_after_commit_subscribers(self) -> None:
        self.calls.append("discarded")


@pytest.fixture
def pooler(tmp_path) -> ConnectionPooler:
    pooler = ConnectionPooler(f"sqlite:///{tmp_path}/{{database_name}}.db", maximum_open_engines=2)
    with pooler.session_for_tenant(Tenant("tenant_a")) as session:
        session.execute(text("CREATE TABLE marker (name TEXT)"))
        session.commit()
    yield pooler
    pooler.dispose_every_engine()


def _count(pooler: ConnectionPooler) -> int:
    with pooler.session_for_tenant(Tenant("tenant_a")) as session:
        return session.execute(text("SELECT count(*) FROM marker")).scalar_one()


def test_a_unit_of_work_commits_then_runs_the_after_commit_subscribers(pooler) -> None:
    dispatcher = RecordingDispatcher()

    with tenant_unit_of_work(pooler, Tenant("tenant_a"), lambda session, tenant: dispatcher) as unit:
        unit.session.execute(text("INSERT INTO marker VALUES ('saved')"))

    assert (_count(pooler), dispatcher.calls) == (1, ["after commit"])


def test_a_failing_unit_of_work_rolls_back_and_discards_what_waited_for_the_commit(pooler) -> None:
    dispatcher = RecordingDispatcher()

    with pytest.raises(RuntimeError):
        with tenant_unit_of_work(pooler, Tenant("tenant_a"), lambda session, tenant: dispatcher) as unit:
            unit.session.execute(text("INSERT INTO marker VALUES ('lost')"))
            raise RuntimeError("the use case failed")

    assert (_count(pooler), dispatcher.calls) == (0, ["discarded"])


def test_the_dependency_injects_the_session_of_the_tenant_the_resolver_returns(pooler) -> None:
    dispatcher = RecordingDispatcher()
    application = FastAPI()
    application.state.connection_pooler = pooler
    application.state.build_unit_dispatcher = lambda session, tenant: dispatcher
    get_session = tenant_database_session_dependency(lambda: Tenant("tenant_a"))

    @application.post("/markers", status_code=201)
    def add_marker(session=Depends(get_session, scope="function")) -> None:
        session.execute(text("INSERT INTO marker VALUES ('over http')"))

    assert TestClient(application).post("/markers").status_code == 201
    assert (_count(pooler), dispatcher.calls) == (1, ["after commit"])
