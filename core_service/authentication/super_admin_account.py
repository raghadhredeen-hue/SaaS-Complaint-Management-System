"""A super admin, the platform owner (FR-01), independent of any database.

Super admins live in the directory database, not in a tenant's: they manage the tenants and
belong to none. The first one is created from the platform setup page (`PlatformSetup`).
"""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class SuperAdminAccount:
    super_admin_account_id: UUID
    email: str
    display_name: str
    password_version: int = 1


@dataclass(frozen=True, slots=True)
class SuperAdminCredentials:
    """Only the platform login reads the password hash."""

    super_admin_account: SuperAdminAccount
    password_hash: str
