"""In-memory implementation of the complaint form version reader and writer (FR-09)."""

from dataclasses import replace
from uuid import UUID

from core_service.dynamic_form_engine.complaint_form_version import ComplaintFormVersion, ComplaintFormVersionStatus


class InMemoryComplaintFormVersionRepository:
    def __init__(self) -> None:
        self.versions: dict[UUID, ComplaintFormVersion] = {}
        self.publishing_lock_count = 0

    def find_published_complaint_form(self) -> ComplaintFormVersion | None:
        published = [v for v in self.versions.values() if v.status is ComplaintFormVersionStatus.PUBLISHED]
        assert len(published) <= 1, "the collection keeps one published version"
        return published[0] if published else None

    def find_complaint_form_version(self, complaint_form_version_id: UUID) -> ComplaintFormVersion | None:
        return self.versions.get(complaint_form_version_id)

    def lock_complaint_form_for_publishing(self) -> ComplaintFormVersion | None:
        self.publishing_lock_count += 1
        return self.find_published_complaint_form()

    def publish_complaint_form_version(self, version: ComplaintFormVersion, archived_version_id: UUID | None) -> None:
        if archived_version_id is not None:
            self.versions[archived_version_id] = replace(
                self.versions[archived_version_id], status=ComplaintFormVersionStatus.ARCHIVED
            )
        self.versions[version.complaint_form_version_id] = version
