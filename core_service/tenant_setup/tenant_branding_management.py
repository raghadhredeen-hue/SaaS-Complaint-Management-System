"""`TenantBrandingManagement`: the tenant admin sets the organization's main colour and logo (FR-04).

The route has already checked `tenant_branding.manage` (tenant admin only). Each change locks the
row, so two admins saving at once save one after the other, and dispatches `TenantBrandingRevised`
(the audit log records it, FR-23). A save that changes nothing dispatches nothing.

A new logo is stored under a new id before the row names it; the file of the logo it replaces, or
of the one removed, is deleted after the commit only (`subscribe_replaced_logo_files_deletion`), so a
rolled-back change keeps its logo. `open_current_logo` serves the logo to anyone who knows its
address (the login page, the emails): only the current one is served.
"""

import logging
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from typing import BinaryIO
from uuid import UUID, uuid4

from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.repositories.tenant_setup.tenant_branding_repository_protocols import (
    TenantBrandingReader,
    TenantBrandingWriter,
)
from core_service.tenant_file_storage.tenant_file_storage_protocol import TenantFileNotFound, TenantFileStorage
from core_service.tenant_setup.tenant_branding import (
    MAXIMUM_TENANT_LOGO_SIZE_IN_BYTES,
    TenantBranding,
    TenantLogo,
    checked_brand_color,
    detect_tenant_logo_file_type,
    tenant_logo_file_key,
)
from core_service.tenant_setup.tenant_setup_domain_errors import (
    TenantLogoNotFound,
    TenantLogoTooLarge,
    TenantLogoTypeNotAllowed,
)
from core_service.tenant_setup.tenant_setup_domain_events import TenantBrandingRevised

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    return datetime.now(UTC)


class TenantBrandingManagement:
    def __init__(
        self,
        tenant_branding_writer: TenantBrandingWriter,
        tenant_file_storage: TenantFileStorage,
        domain_event_dispatcher: DomainEventDispatcher,
        current_time: Callable[[], datetime] = _utc_now,
        new_logo_id: Callable[[], UUID] = uuid4,
    ) -> None:
        self._writer = tenant_branding_writer
        self._storage = tenant_file_storage
        self._dispatcher = domain_event_dispatcher
        self._current_time = current_time
        self._new_logo_id = new_logo_id

    def set_brand_color(self, account: AuthenticatedAccount, brand_color: str | None) -> TenantBranding:
        """None goes back to the platform's colour."""
        color = checked_brand_color(brand_color)
        current = self._writer.lock_tenant_branding().branding
        if color == current.brand_color:
            return current
        return self._save(account, replace(current, brand_color=color), {"brand_color": color}, replaced_logo_id=None)

    def replace_logo(self, account: AuthenticatedAccount, content: BinaryIO) -> TenantBranding:
        data = content.read(MAXIMUM_TENANT_LOGO_SIZE_IN_BYTES + 1)
        if len(data) > MAXIMUM_TENANT_LOGO_SIZE_IN_BYTES:
            raise TenantLogoTooLarge(MAXIMUM_TENANT_LOGO_SIZE_IN_BYTES)
        file_type = detect_tenant_logo_file_type(data)
        if file_type is None:
            raise TenantLogoTypeNotAllowed()
        current = self._writer.lock_tenant_branding().branding
        logo = TenantLogo(self._new_logo_id(), file_type)
        self._storage.save_file(logo.file_key, data)
        return self._save(
            account, replace(current, logo=logo), {"logo_id": str(logo.logo_id)},
            replaced_logo_id=current.logo.logo_id if current.logo else None,
        )

    def remove_logo(self, account: AuthenticatedAccount) -> TenantBranding:
        current = self._writer.lock_tenant_branding().branding
        if current.logo is None:
            return current
        return self._save(account, replace(current, logo=None), {"logo_id": None}, replaced_logo_id=current.logo.logo_id)

    def _save(
        self, account: AuthenticatedAccount, branding: TenantBranding, changed_values: dict[str, str | None],
        replaced_logo_id: UUID | None,
    ) -> TenantBranding:
        self._writer.save_tenant_branding(branding, self._current_time(), account.account_id)
        self._dispatcher.dispatch(TenantBrandingRevised(account.account_id, changed_values, replaced_logo_id))
        return branding


class TenantLogoReading:
    """The current logo's file, for its public address (no login: the login page and the emails show it)."""

    def __init__(self, tenant_branding_reader: TenantBrandingReader, tenant_file_storage: TenantFileStorage) -> None:
        self._reader = tenant_branding_reader
        self._storage = tenant_file_storage

    def open_current_logo(self, logo_id: UUID) -> tuple[TenantLogo, BinaryIO]:
        logo = self._reader.get_tenant_branding().branding.logo
        if logo is None or logo.logo_id != logo_id:
            raise TenantLogoNotFound(logo_id)
        try:
            return logo, self._storage.open_file(logo.file_key)
        except TenantFileNotFound:
            logger.error("The file of logo %s is missing from the storage.", logo_id)
            raise TenantLogoNotFound(logo_id) from None


def subscribe_replaced_logo_files_deletion(
    subscriptions: DomainEventSubscriptions, tenant_file_storage: TenantFileStorage
) -> None:
    """After the commit only: a rolled-back change keeps the logo it would have replaced."""

    def delete_replaced_file(revised: TenantBrandingRevised) -> None:
        if revised.replaced_logo_id is not None:
            tenant_file_storage.delete_file(tenant_logo_file_key(revised.replaced_logo_id))

    subscriptions.subscribe_after_commit(TenantBrandingRevised, delete_replaced_file)
