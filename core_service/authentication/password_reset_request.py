"""One request for a password reset link, as the request log keeps it (FR-27).

The email address is kept only as its SHA-256 digest: the log can count the
requests for an address without keeping the addresses people typed, including
those that belong to no account.
"""

import hashlib
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

EMAIL_DIGEST_LENGTH = 64  # SHA-256, hexadecimal


def requested_email_digest(email: str) -> str:
    return hashlib.sha256(email.strip().lower().encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class PasswordResetRequest:
    password_reset_request_id: UUID
    requested_email_digest: str
    requested_at: datetime
