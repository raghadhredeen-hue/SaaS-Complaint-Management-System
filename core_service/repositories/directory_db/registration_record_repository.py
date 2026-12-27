"""`SqlAlchemyRegistrationRecords`: the accepted registrations per address digest (step 21), in the directory database.

Each method opens its own session: a customer registers in a tenant database, and its record must not
depend on that request's transaction.
"""

from collections.abc import Callable
from datetime import datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from core_service.authentication.registration_limit import RegistrationKind
from core_service.repositories.directory_db.directory_database_tables import RegistrationRow


class SqlAlchemyRegistrationRecords:
    def __init__(self, directory_session_factory: Callable[[], Session]) -> None:
        self._session_factory = directory_session_factory

    def list_registration_times(self, address_digest: str, kind: RegistrationKind, since: datetime) -> list[datetime]:
        with self._session_factory() as session:
            return list(session.scalars(
                select(RegistrationRow.registered_at)
                .where(
                    RegistrationRow.client_address_digest == address_digest,
                    RegistrationRow.registration_kind == kind.value,
                    RegistrationRow.registered_at > since,
                )
                .order_by(RegistrationRow.registered_at)
            ))

    def record_registration(self, address_digest: str, kind: RegistrationKind, registered_at: datetime) -> None:
        with self._session_factory() as session, session.begin():
            session.add(RegistrationRow(
                registration_id=uuid4(), client_address_digest=address_digest,
                registration_kind=kind.value, registered_at=registered_at,
            ))
