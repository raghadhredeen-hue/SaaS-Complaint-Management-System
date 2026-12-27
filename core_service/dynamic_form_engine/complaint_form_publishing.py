"""`ComplaintFormPublishing`: the tenant admin saves the complaint form, which publishes it as a new version (FR-09).

The route has already checked `complaint_form.manage` (tenant admin only). Here: at most
`MAXIMUM_COMPLAINT_FORM_FIELDS` fields; a field sent with a key must be one of the published
form's fields, sent once, with its type unchanged; a field sent without a key is new and gets
one. The published version is archived and the new one published together, under one lock.
Saving the same fields again publishes nothing. Times are kept to the millisecond, as the
Document Database stores them, so a version reads back exactly as it was published.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from core_service.complaint_api.complaint_api_domain_errors import ComplaintFormDefinitionInvalid
from core_service.dynamic_form_engine.complaint_form_version import (
    MAXIMUM_COMPLAINT_FORM_FIELDS,
    ComplaintFormField,
    ComplaintFormFieldType,
    ComplaintFormVersion,
    ComplaintFormVersionStatus,
)
from core_service.repositories.dynamic_form_engine.complaint_form_version_repository_protocols import (
    ComplaintFormVersionReader,
    ComplaintFormVersionWriter,
)


@dataclass(frozen=True, slots=True)
class ComplaintFormFieldChanges:
    """One field as the tenant admin sent it: `key` is None for a new field."""

    key: str | None
    field_type: ComplaintFormFieldType
    label_ar: str
    label_en: str
    is_required: bool


def _utc_now() -> datetime:
    now = datetime.now(UTC)
    return now.replace(microsecond=now.microsecond // 1000 * 1000)


def _new_field_key() -> str:
    return f"field_{uuid4().hex[:12]}"


class ComplaintFormPublishing:
    def __init__(
        self,
        complaint_form_version_reader: ComplaintFormVersionReader,
        complaint_form_version_writer: ComplaintFormVersionWriter,
        current_time: Callable[[], datetime] = _utc_now,
        new_version_id: Callable[[], UUID] = uuid4,
        new_field_key: Callable[[], str] = _new_field_key,
    ) -> None:
        self._reader = complaint_form_version_reader
        self._writer = complaint_form_version_writer
        self._current_time = current_time
        self._new_version_id = new_version_id
        self._new_field_key = new_field_key

    def published_complaint_form(self) -> ComplaintFormVersion | None:
        return self._reader.find_published_complaint_form()

    def publish_complaint_form(
        self, sent_fields: Sequence[ComplaintFormFieldChanges], published_by_account_id: UUID
    ) -> ComplaintFormVersion | None:
        """The published version after saving: the new one, or the current one when nothing changed (None: still no form)."""
        if len(sent_fields) > MAXIMUM_COMPLAINT_FORM_FIELDS:
            raise ComplaintFormDefinitionInvalid("too_many_fields")
        published = self._writer.lock_complaint_form_for_publishing()
        fields = self._fields_to_publish(sent_fields, published)
        if (published.fields if published else ()) == fields:
            return published
        version = ComplaintFormVersion(
            complaint_form_version_id=self._new_version_id(),
            version_number=(published.version_number if published else 0) + 1,
            fields=fields,
            status=ComplaintFormVersionStatus.PUBLISHED,
            published_at=self._current_time(),
            published_by_account_id=published_by_account_id,
        )
        self._writer.publish_complaint_form_version(version, published.complaint_form_version_id if published else None)
        return version

    def _fields_to_publish(
        self, sent_fields: Sequence[ComplaintFormFieldChanges], published: ComplaintFormVersion | None
    ) -> tuple[ComplaintFormField, ...]:
        seen_keys: set[str] = set()
        fields = []
        for sent in sent_fields:
            if sent.key is None:
                key = self._new_field_key()
            else:
                current = published.field_with_key(sent.key) if published else None
                if current is None:
                    raise ComplaintFormDefinitionInvalid("unknown_field_key", sent.key)
                if sent.key in seen_keys:
                    raise ComplaintFormDefinitionInvalid("duplicate_field_key", sent.key)
                if current.field_type is not sent.field_type:
                    raise ComplaintFormDefinitionInvalid("field_type_changed", sent.key)
                key = sent.key
            seen_keys.add(key)
            fields.append(ComplaintFormField(key, sent.field_type, sent.label_ar.strip(), sent.label_en.strip(), sent.is_required))
        return tuple(fields)
