"""What the complaint form use cases need from storage (FR-09); the Document Database implementation is in the repository."""

from typing import Protocol
from uuid import UUID

from core_service.dynamic_form_engine.complaint_form_version import ComplaintFormVersion


class ComplaintFormVersionReader(Protocol):
    def find_published_complaint_form(self) -> ComplaintFormVersion | None: ...

    def find_complaint_form_version(self, complaint_form_version_id: UUID) -> ComplaintFormVersion | None: ...


class ComplaintFormVersionWriter(Protocol):
    def lock_complaint_form_for_publishing(self) -> ComplaintFormVersion | None:
        """The published version, with publishing locked until the transaction ends (two saves at once: one after the other)."""
        ...

    def publish_complaint_form_version(self, version: ComplaintFormVersion, archived_version_id: UUID | None) -> None:
        """Archives the previously published version (if any) and adds the new one, both or neither."""
        ...
