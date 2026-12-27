"""`SqlAlchemyPasswordResetRequestRepository`: implements `PasswordResetRequestLog` on PostgreSQL."""

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from core_service.authentication.password_reset_request import PasswordResetRequest
from core_service.repositories.authentication.password_reset_request_tables import PasswordResetRequestRow

_LOCK_NAMESPACE = "password_reset_requests:"


class SqlAlchemyPasswordResetRequestRepository:
    def __init__(self, tenant_database_session: Session) -> None:
        self._session = tenant_database_session

    def lock_requests_for(self, requested_email_digest: str) -> None:
        # A transaction-level advisory lock on this address only: other addresses are never blocked.
        self._session.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(_LOCK_NAMESPACE + requested_email_digest, 0))))

    def latest_request_times(self, requested_email_digest: str, count: int) -> list[datetime]:
        return list(
            self._session.scalars(
                select(PasswordResetRequestRow.requested_at)
                .where(PasswordResetRequestRow.requested_email_digest == requested_email_digest)
                .order_by(PasswordResetRequestRow.requested_at.desc())
                .limit(count)
            )
        )

    def record_request(self, request: PasswordResetRequest) -> None:
        self._session.add(
            PasswordResetRequestRow(
                password_reset_request_id=request.password_reset_request_id,
                requested_email_digest=request.requested_email_digest,
                requested_at=request.requested_at,
            )
        )
        self._session.flush()
