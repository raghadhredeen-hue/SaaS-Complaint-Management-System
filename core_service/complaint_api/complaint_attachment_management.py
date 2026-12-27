"""`ComplaintAttachmentManagement`: attach, list, open and remove the files of a complaint (FR-30).

Every action first applies the complaint's visibility (`ComplaintVisibilityCheck`):
a complaint the account does not see answers "not found", as everywhere else.
The rules themselves are in `complaint_attachment.py`. Adding a file locks the
complaint, so the limit holds for two files sent at once and the complaint is
not closed while a file is added.

The file is stored before its row is written. If the transaction is then rolled
back, the stored file is left without a row (nobody can reach it); never a row
without its file. For the same reason a removed file is deleted from the storage
only after the commit (`subscribe_removed_attachment_files_deletion`).
"""

import logging
import re
import unicodedata
from collections.abc import Callable
from datetime import UTC, datetime
from typing import BinaryIO
from uuid import UUID, uuid4

from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityCheck
from core_service.complaint_api.complaint_api_domain_errors import (
    ComplaintAttachmentLimitReached,
    ComplaintAttachmentNotFound,
    ComplaintAttachmentRemovalNotAllowed,
    ComplaintAttachmentTooLarge,
    ComplaintAttachmentTypeNotAllowed,
    ComplaintClosedForAttachments,
)
from core_service.complaint_api.complaint_attachment import (
    MAXIMUM_COMPLAINT_ATTACHMENT_FILE_NAME_LENGTH,
    MAXIMUM_COMPLAINT_ATTACHMENT_SIZE_IN_BYTES,
    MAXIMUM_COMPLAINT_ATTACHMENTS,
    ComplaintAttachment,
    complaint_attachment_file_key,
)
from core_service.complaint_api.complaint_attachment_file_types import detect_complaint_attachment_file_type
from core_service.complaint_lifecycle.complaint_domain_events import (
    ComplaintAttachmentAdded,
    ComplaintAttachmentRemoved,
)
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.repositories.complaint_api.complaint_attachment_repository_protocols import (
    ComplaintAttachmentReader,
    ComplaintAttachmentWriter,
)
from core_service.tenant_file_storage.tenant_file_storage_protocol import TenantFileNotFound, TenantFileStorage

logger = logging.getLogger(__name__)

_FILE_NAME_WITHOUT_EXTENSION = "attachment"
# Text direction marks can make "fdp.exe" read as "exe.pdf"; they never belong in a file name.
_DIRECTION_MARKS = re.compile("[‎‏‪-‮⁦-⁩]")


def _utc_now() -> datetime:
    return datetime.now(UTC)


class ComplaintAttachmentManagement:
    def __init__(
        self,
        complaint_visibility_check: ComplaintVisibilityCheck,
        complaint_attachment_reader: ComplaintAttachmentReader,
        complaint_attachment_writer: ComplaintAttachmentWriter,
        tenant_file_storage: TenantFileStorage,
        domain_event_dispatcher: DomainEventDispatcher,
        current_time: Callable[[], datetime] = _utc_now,
        new_attachment_id: Callable[[], UUID] = uuid4,
    ) -> None:
        self._visibility = complaint_visibility_check
        self._reader = complaint_attachment_reader
        self._writer = complaint_attachment_writer
        self._storage = tenant_file_storage
        self._dispatcher = domain_event_dispatcher
        self._current_time = current_time
        self._new_attachment_id = new_attachment_id

    def add_attachment(
        self, account: AuthenticatedAccount, complaint_id: UUID, sent_file_name: str, content: BinaryIO
    ) -> ComplaintAttachment:
        self._visibility.ensure_account_may_view_complaint(account, complaint_id)
        data = content.read(MAXIMUM_COMPLAINT_ATTACHMENT_SIZE_IN_BYTES + 1)
        if len(data) > MAXIMUM_COMPLAINT_ATTACHMENT_SIZE_IN_BYTES:
            raise ComplaintAttachmentTooLarge()
        file_name = cleaned_attachment_file_name(sent_file_name)
        file_type = detect_complaint_attachment_file_type(file_name, data)
        if file_type is None:
            raise ComplaintAttachmentTypeNotAllowed()
        self._ensure_attachments_can_change(complaint_id)
        if self._writer.count_complaint_attachments(complaint_id) >= MAXIMUM_COMPLAINT_ATTACHMENTS:
            raise ComplaintAttachmentLimitReached()

        attachment = ComplaintAttachment(
            complaint_attachment_id=self._new_attachment_id(),
            complaint_id=complaint_id,
            file_name=file_name,
            file_type=file_type,
            size_in_bytes=len(data),
            uploaded_by_account_id=account.account_id,
            uploaded_by_customer=account.is_customer,
            uploaded_at=self._current_time(),
        )
        self._storage.save_file(attachment.file_key, data)
        self._writer.add_complaint_attachment(attachment)
        self._dispatcher.dispatch(ComplaintAttachmentAdded(
            complaint_id, attachment.complaint_attachment_id, file_name, len(data), account.account_id
        ))
        return attachment

    def list_attachments(self, account: AuthenticatedAccount, complaint_id: UUID) -> list[ComplaintAttachment]:
        self._visibility.ensure_account_may_view_complaint(account, complaint_id)
        return [
            attachment
            for attachment in self._reader.list_complaint_attachments(complaint_id)
            if _account_sees(account, attachment)
        ]

    def open_attachment(
        self, account: AuthenticatedAccount, complaint_id: UUID, complaint_attachment_id: UUID
    ) -> tuple[ComplaintAttachment, BinaryIO]:
        attachment = self._visible_attachment(account, complaint_id, complaint_attachment_id)
        try:
            return attachment, self._storage.open_file(attachment.file_key)
        except TenantFileNotFound:
            logger.error("The file of attachment %s is missing from the storage.", complaint_attachment_id)
            raise ComplaintAttachmentNotFound(complaint_attachment_id) from None

    def remove_attachment(self, account: AuthenticatedAccount, complaint_id: UUID, complaint_attachment_id: UUID) -> None:
        attachment = self._visible_attachment(account, complaint_id, complaint_attachment_id)
        if attachment.uploaded_by_account_id != account.account_id:
            raise ComplaintAttachmentRemovalNotAllowed(complaint_attachment_id)
        self._ensure_attachments_can_change(complaint_id)
        self._writer.remove_complaint_attachment(complaint_attachment_id)
        self._dispatcher.dispatch(ComplaintAttachmentRemoved(
            complaint_id, complaint_attachment_id, attachment.file_name, account.account_id
        ))

    def _visible_attachment(
        self, account: AuthenticatedAccount, complaint_id: UUID, complaint_attachment_id: UUID
    ) -> ComplaintAttachment:
        self._visibility.ensure_account_may_view_complaint(account, complaint_id)
        attachment = self._reader.find_complaint_attachment(complaint_id, complaint_attachment_id)
        if attachment is None or not _account_sees(account, attachment):
            raise ComplaintAttachmentNotFound(complaint_attachment_id)
        return attachment

    def _ensure_attachments_can_change(self, complaint_id: UUID) -> None:
        if self._writer.lock_complaint_for_attachment_change(complaint_id) is ComplaintStatus.CLOSED:
            raise ComplaintClosedForAttachments(complaint_id)


def _account_sees(account: AuthenticatedAccount, attachment: ComplaintAttachment) -> bool:
    """The staff see every file; the customer only the files the customer attached."""
    return attachment.uploaded_by_customer or not account.is_customer


def cleaned_attachment_file_name(sent_file_name: str) -> str:
    """The name without folders, control characters or direction marks, at most 255 characters, extension kept."""
    name = sent_file_name.replace("\\", "/").rsplit("/", 1)[-1]
    name = _DIRECTION_MARKS.sub("", name)
    name = "".join(" " if unicodedata.category(character) == "Cc" else character for character in name)
    name = " ".join(name.split())
    stem, dot, extension = name.rpartition(".")
    if not dot:
        stem, extension = name, ""
    else:
        extension = "." + extension
    stem = stem.strip() or _FILE_NAME_WITHOUT_EXTENSION
    return stem[: MAXIMUM_COMPLAINT_ATTACHMENT_FILE_NAME_LENGTH - len(extension)] + extension


def subscribe_removed_attachment_files_deletion(
    subscriptions: DomainEventSubscriptions, tenant_file_storage: TenantFileStorage
) -> None:
    """After the commit only: a rolled-back removal keeps its file."""

    def delete_removed_file(removed: ComplaintAttachmentRemoved) -> None:
        tenant_file_storage.delete_file(
            complaint_attachment_file_key(removed.complaint_id, removed.complaint_attachment_id)
        )

    subscriptions.subscribe_after_commit(ComplaintAttachmentRemoved, delete_removed_file)
