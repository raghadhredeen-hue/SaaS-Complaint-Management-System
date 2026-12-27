"""How many accounts one network address may register in an hour (step 21 hardening, FR-38 and FR-01).

- At most `REGISTRATIONS_PER_HOUR`: 5 customers and 2 organizations from one address in any hour, across every
  tenant (an organization's registration creates a database, so it is the stricter one). One more is refused
  with the moment the next one is allowed.
- Only accepted registrations count: a form refused for another reason (an email already used) costs nothing.
- The address is kept as its SHA-256 digest only. Behind the reverse proxy it is the client's, as nginx passes
  it on (`--proxy-headers`).

The records live in the directory database, in their own transaction (`RegistrationRecords`).
"""

import hashlib
from collections.abc import Callable, Sequence
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Final, Protocol

from fastapi import Request

from core_service.authentication.authentication_domain_errors import RegistrationsLimitReached


class RegistrationKind(StrEnum):
    CUSTOMER = "customer"
    TENANT = "tenant"


REGISTRATIONS_PER_HOUR: Final = {RegistrationKind.CUSTOMER: 5, RegistrationKind.TENANT: 2}
REGISTRATION_WINDOW: Final = timedelta(hours=1)


def client_address_digest(client_address: str) -> str:
    return hashlib.sha256(client_address.strip().lower().encode("utf-8")).hexdigest()


def client_address_of(request: Request) -> str:
    """The client's network address: behind nginx, uvicorn takes it from the header nginx sets (`--proxy-headers`)."""
    return request.client.host if request.client else "unknown"


def next_registration_allowed_at(
    kind: RegistrationKind, registered_at_oldest_first: Sequence[datetime], now: datetime
) -> datetime | None:
    """None when one more is allowed now; otherwise when the oldest registration of the window leaves it."""
    in_window = [moment for moment in registered_at_oldest_first if now - moment < REGISTRATION_WINDOW]
    if len(in_window) < REGISTRATIONS_PER_HOUR[kind]:
        return None
    return in_window[len(in_window) - REGISTRATIONS_PER_HOUR[kind]] + REGISTRATION_WINDOW


class RegistrationRecords(Protocol):
    def list_registration_times(self, address_digest: str, kind: RegistrationKind, since: datetime) -> list[datetime]:
        """Oldest first."""
        ...

    def record_registration(self, address_digest: str, kind: RegistrationKind, registered_at: datetime) -> None:
        """In its own transaction, committed before it returns."""
        ...


def _utc_now() -> datetime:
    return datetime.now(UTC)


class RegistrationLimit:
    def __init__(self, registration_records: RegistrationRecords, current_time: Callable[[], datetime] = _utc_now) -> None:
        self._records = registration_records
        self._current_time = current_time

    def ensure_allowed(self, client_address: str, kind: RegistrationKind) -> None:
        now = self._current_time()
        times = self._records.list_registration_times(client_address_digest(client_address), kind, now - REGISTRATION_WINDOW)
        allowed_at = next_registration_allowed_at(kind, times, now)
        if allowed_at is not None:
            raise RegistrationsLimitReached(kind.value, allowed_at)

    def record(self, client_address: str, kind: RegistrationKind) -> None:
        self._records.record_registration(client_address_digest(client_address), kind, self._current_time())
