"""The interface on the log of password reset link requests (FR-27)."""

from datetime import datetime
from typing import Protocol

from core_service.authentication.password_reset_request import PasswordResetRequest


class PasswordResetRequestLog(Protocol):
    def lock_requests_for(self, requested_email_digest: str) -> None:
        """Until the transaction ends, so two requests sent at once for one address are counted one after the other."""
        ...

    def latest_request_times(self, requested_email_digest: str, count: int) -> list[datetime]:
        """The latest first."""
        ...

    def record_request(self, request: PasswordResetRequest) -> None: ...
