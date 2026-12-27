"""In-memory implementation of `PasswordResetRequestLog` (password reset link requests, FR-27)."""

from datetime import datetime

from core_service.authentication.password_reset_request import PasswordResetRequest


class InMemoryPasswordResetRequestRepository:
    def __init__(self) -> None:
        self.requests: list[PasswordResetRequest] = []
        self.locked_digests: list[str] = []

    def lock_requests_for(self, requested_email_digest: str) -> None:
        self.locked_digests.append(requested_email_digest)

    def latest_request_times(self, requested_email_digest: str, count: int) -> list[datetime]:
        times = sorted((r.requested_at for r in self.requests if r.requested_email_digest == requested_email_digest), reverse=True)
        return times[:count]

    def record_request(self, request: PasswordResetRequest) -> None:
        self.requests.append(request)
