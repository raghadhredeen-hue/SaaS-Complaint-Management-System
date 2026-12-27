"""An account inside a tenant (tenant admin, employee or customer), independent of any database.

An employee belongs to at most one department (FR-06), shown when the tenant admin assigns a
complaint (D18), and has exactly one role (FR-07), which narrows their permissions. Tenant admins
and customers have neither. The phone number is optional (FR-26, FR-38).
"""

import re
from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID

from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_domain_errors import PhoneNumberInvalid

MAXIMUM_EMAIL_LENGTH = 254
MAXIMUM_DISPLAY_NAME_LENGTH = 120
MINIMUM_PASSWORD_LENGTH = 8
MAXIMUM_PASSWORD_LENGTH = 200
MAXIMUM_PHONE_NUMBER_LENGTH = 30

# Digits, spaces, dashes, parentheses and a leading +; at least 6 digits. Arabic-Indic and Persian digits are
# turned into 0-9 first, so a number typed on an Arabic keyboard is accepted and stored the same way.
_PHONE_NUMBER_PATTERN = re.compile(r"^\+?[0-9 ()\-]+$")
_EASTERN_DIGITS = str.maketrans({**{chr(0x0660 + d): str(d) for d in range(10)}, **{chr(0x06F0 + d): str(d) for d in range(10)}})
# Something before and after the @, and a dot in the domain: the browser checks the rest.
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class InterfaceLanguage(StrEnum):
    ARABIC = "ar"
    ENGLISH = "en"


@dataclass(frozen=True, slots=True)
class UserAccount:
    user_account_id: UUID
    email: str
    display_name: str
    account_type: AccountType
    preferred_language: InterfaceLanguage
    is_active: bool
    department_id: UUID | None = None
    # Raised by each password reset or change (FR-27): older access tokens and reset links stop working.
    password_version: int = 1
    phone_number: str | None = None
    role_id: UUID | None = None  # an employee's role (FR-07); None for tenant admins and customers


@dataclass(frozen=True, slots=True)
class UserAccountCredentials:
    """Only the login reads the password hash; nothing else receives it."""

    user_account: UserAccount
    password_hash: str


def cleaned_phone_number(typed: str) -> str | None:
    """The number as stored: trimmed, with 0-9 digits; None when empty. Raises `PhoneNumberInvalid`."""
    number = " ".join(typed.translate(_EASTERN_DIGITS).split())
    if not number:
        return None
    digit_count = sum(character.isdigit() for character in number)
    if len(number) > MAXIMUM_PHONE_NUMBER_LENGTH or not _PHONE_NUMBER_PATTERN.match(number) or digit_count < 6:
        raise PhoneNumberInvalid()
    return number


def is_plausible_email(email: str) -> bool:
    return bool(_EMAIL_PATTERN.match(email.strip()))
