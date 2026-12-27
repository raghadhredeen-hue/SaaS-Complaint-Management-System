"""In-memory failed login and registration records (step 21): the same rules as the SQL repositories."""

from datetime import datetime

from core_service.authentication.login_attempt_limit import (
    FailedLogins,
    failed_logins_after_one_more,
)
from core_service.authentication.registration_limit import RegistrationKind


class InMemoryFailedLoginRecords:
    def __init__(self) -> None:
        self.records: dict[str, FailedLogins] = {}

    def find_failed_logins(self, email_digest: str) -> FailedLogins | None:
        return self.records.get(email_digest)

    def record_failed_login(self, email_digest: str, now: datetime) -> FailedLogins:
        self.records[email_digest] = failed_logins_after_one_more(self.records.get(email_digest), now)
        return self.records[email_digest]

    def clear_failed_logins(self, email_digest: str) -> None:
        self.records.pop(email_digest, None)


class InMemoryRegistrationRecords:
    def __init__(self) -> None:
        self.records: list[tuple[str, RegistrationKind, datetime]] = []

    def list_registration_times(self, address_digest: str, kind: RegistrationKind, since: datetime) -> list[datetime]:
        return sorted(moment for digest, recorded_kind, moment in self.records
                      if digest == address_digest and recorded_kind is kind and moment > since)

    def record_registration(self, address_digest: str, kind: RegistrationKind, registered_at: datetime) -> None:
        self.records.append((address_digest, kind, registered_at))
