"""`SqlAlchemyFailedLoginRecords`: implements `FailedLoginRecords` on a tenant database or on the directory database.

Each method opens its own session and commits it before returning: a failed login is refused by raising,
which rolls the request's own transaction back, and the count must stay. The row is locked while one more
failure is added, so two wrong passwords at once both count.
"""

from collections.abc import Callable
from datetime import datetime

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from core_service.authentication.login_attempt_limit import (
    FailedLogins,
    failed_logins_after_one_more,
)


class SqlAlchemyFailedLoginRecords:
    def __init__(self, session_factory: Callable[[], Session], row_class: type) -> None:
        """`row_class`: `FailedLoginRow` (a tenant's accounts) or `FailedSuperAdminLoginRow` (the super admins)."""
        self._session_factory = session_factory
        self._row = row_class

    def find_failed_logins(self, email_digest: str) -> FailedLogins | None:
        with self._session_factory() as session:
            row = session.get(self._row, email_digest)
            return _failed_logins_of(row) if row is not None else None

    def record_failed_login(self, email_digest: str, now: datetime) -> FailedLogins:
        with self._session_factory() as session, session.begin():
            session.execute(
                insert(self._row)
                .values(email_digest=email_digest, failed_count=0, last_failed_at=now, locked_until=None)
                .on_conflict_do_nothing(index_elements=["email_digest"])
            )
            row = session.execute(select(self._row).where(self._row.email_digest == email_digest).with_for_update()).scalar_one()
            previous = _failed_logins_of(row) if row.failed_count > 0 else None
            recorded = failed_logins_after_one_more(previous, now)
            session.execute(
                update(self._row)
                .where(self._row.email_digest == email_digest)
                .values(failed_count=recorded.failed_count, last_failed_at=recorded.last_failed_at, locked_until=recorded.locked_until)
            )
            return recorded

    def clear_failed_logins(self, email_digest: str) -> None:
        with self._session_factory() as session, session.begin():
            session.execute(delete(self._row).where(self._row.email_digest == email_digest))


def _failed_logins_of(row) -> FailedLogins:
    return FailedLogins(row.failed_count, row.last_failed_at, row.locked_until)
