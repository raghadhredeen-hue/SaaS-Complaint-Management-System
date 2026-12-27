"""How many wrong passwords in a row one email may have before its logins wait (FR-25 hardening, step 21).

- After `MAXIMUM_FAILED_LOGINS_IN_A_ROW` failed logins in a row, the email's logins wait `LOCK_DURATION`,
  even with the right password; the login box says until when.
- A successful login clears the count. A failure more than `LOCK_DURATION` after the previous one starts
  a new count, so a few typos spread over weeks never lock anyone.
- The count is kept per email (its SHA-256 digest, never the address), whether an account has it or not,
  so the answer never tells whether an email exists (as for password reset links, FR-27).

The same rule guards the tenant accounts (each tenant database keeps its own count) and the super admins
(the directory database). The records are written in their own transaction (`FailedLoginRecords`): the
refusal that follows rolls the request back, and the count must survive it.
"""

import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Final, Protocol

from core_service.authentication.authentication_domain_errors import LoginTemporarilyLocked

MAXIMUM_FAILED_LOGINS_IN_A_ROW: Final = 5
LOCK_DURATION: Final = timedelta(minutes=15)


def login_email_digest(email: str) -> str:
    return hashlib.sha256(email.strip().lower().encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class FailedLogins:
    failed_count: int
    last_failed_at: datetime
    locked_until: datetime | None = None

    def lock_in_force_at(self, now: datetime) -> datetime | None:
        return self.locked_until if self.locked_until is not None and self.locked_until > now else None


def failed_logins_after_one_more(previous: FailedLogins | None, now: datetime) -> FailedLogins:
    """The count after one more failure at `now`: a lock that ended, or a long pause, starts a new count."""
    starts_again = (
        previous is None
        or previous.locked_until is not None
        or now - previous.last_failed_at >= LOCK_DURATION
    )
    count = 1 if starts_again else previous.failed_count + 1
    return FailedLogins(count, now, now + LOCK_DURATION if count >= MAXIMUM_FAILED_LOGINS_IN_A_ROW else None)


class FailedLoginRecords(Protocol):
    """Each method runs in its own transaction, committed before it returns."""

    def find_failed_logins(self, email_digest: str) -> FailedLogins | None: ...

    def record_failed_login(self, email_digest: str, now: datetime) -> FailedLogins:
        """Adds one failure (`failed_logins_after_one_more`) with the email's row locked, and returns the result."""
        ...

    def clear_failed_logins(self, email_digest: str) -> None: ...


def _utc_now() -> datetime:
    return datetime.now(UTC)


class LoginAttemptLimit:
    def __init__(self, failed_login_records: FailedLoginRecords, current_time: Callable[[], datetime] = _utc_now) -> None:
        self._records = failed_login_records
        self._current_time = current_time

    def ensure_not_locked(self, email: str) -> None:
        now = self._current_time()
        found = self._records.find_failed_logins(login_email_digest(email))
        locked_until = found.lock_in_force_at(now) if found else None
        if locked_until is not None:
            raise LoginTemporarilyLocked(locked_until, now)

    def record_failure(self, email: str) -> None:
        """Raises `LoginTemporarilyLocked` when this failure is the one that locks."""
        now = self._current_time()
        recorded = self._records.record_failed_login(login_email_digest(email), now)
        if recorded.lock_in_force_at(now) is not None:
            raise LoginTemporarilyLocked(recorded.locked_until, now)

    def record_success(self, email: str) -> None:
        self._records.clear_failed_logins(login_email_digest(email))


class NoLoginAttemptLimit:
    """No limit: for use-case tests about something else than the limit."""

    def ensure_not_locked(self, email: str) -> None: ...

    def record_failure(self, email: str) -> None: ...

    def record_success(self, email: str) -> None: ...
