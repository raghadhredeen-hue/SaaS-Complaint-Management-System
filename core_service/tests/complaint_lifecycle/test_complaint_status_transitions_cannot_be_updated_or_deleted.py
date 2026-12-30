"""Status transitions are only ever added (ADR-015).

In the code: the interfaces have no update or delete method.
In PostgreSQL: the migration 0004 trigger refuses UPDATE, DELETE and TRUNCATE
(needs TEST_POSTGRESQL_ADMIN_URL; skipped otherwise).
"""

import pytest

from core_service.repositories.complaint_lifecycle.complaint_status_transition_repository_protocols import (
    ComplaintStatusTransitionAppender,
    ComplaintStatusTransitionReader,
)


def _protocol_methods(protocol: type) -> set[str]:
    return {name for name, value in vars(protocol).items() if callable(value) and not name.startswith("_")}


def test_no_status_transition_interface_can_change_or_remove_a_row() -> None:
    assert _protocol_methods(ComplaintStatusTransitionAppender) == {"append_transition"}
    assert _protocol_methods(ComplaintStatusTransitionReader) == {"list_transitions_of_complaint"}


@pytest.mark.requires_tenant_database
@pytest.mark.parametrize(
    "rewrite_statement",
    [
        "UPDATE complaint_status_transitions SET transition_reason = 'rewritten'",
        "DELETE FROM complaint_status_transitions",
        # CASCADE: the ratings (migration 0019) reference the transitions, so a plain TRUNCATE is refused even
        # before the trigger; with CASCADE only the trigger stands in the way.
        "TRUNCATE complaint_status_transitions CASCADE",
    ],
)
def test_database_refuses_to_rewrite_status_transitions(tenant_database_session, rewrite_statement) -> None:
    from sqlalchemy import text
    from sqlalchemy.exc import DBAPIError

    from core_service.tests.database_fixtures.tenant_test_data import add_test_complaint

    add_test_complaint(tenant_database_session)  # its registration row is what UPDATE and DELETE would rewrite

    savepoint = tenant_database_session.begin_nested()
    with pytest.raises(DBAPIError, match="append-only"):
        tenant_database_session.execute(text(rewrite_statement))
    savepoint.rollback()
