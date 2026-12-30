"""The complaint form (FR-09, ADR-017): versions of the extra fields a tenant asks for, independent of any database.

Title and description stay real columns of every complaint; the form adds fields after
them. Each time the tenant admin saves the form, a new version is published and the
previous one archived (the owner's decision of 25/11/2026: no separate draft). A complaint
keeps the version it was submitted with, so its answers keep their meaning when the form
changes later.

A field's `key` never changes, even when its labels do; its type cannot change.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

MAXIMUM_COMPLAINT_FORM_FIELDS = 20
MAXIMUM_FORM_FIELD_LABEL_LENGTH = 100
MAXIMUM_TEXT_ANSWER_LENGTH = 500


class ComplaintFormFieldType(StrEnum):
    TEXT = "text"
    NUMBER = "number"
    DATE = "date"  # a calendar day, "YYYY-MM-DD"


class ComplaintFormVersionStatus(StrEnum):
    PUBLISHED = "published"  # the one the customer fills now; at most one
    ARCHIVED = "archived"  # an earlier version, kept for the complaints submitted with it


@dataclass(frozen=True, slots=True)
class ComplaintFormField:
    key: str
    field_type: ComplaintFormFieldType
    label_ar: str
    label_en: str
    is_required: bool


@dataclass(frozen=True, slots=True)
class ComplaintFormVersion:
    complaint_form_version_id: UUID
    version_number: int
    fields: tuple[ComplaintFormField, ...]
    status: ComplaintFormVersionStatus
    published_at: datetime
    published_by_account_id: UUID

    def field_with_key(self, key: str) -> ComplaintFormField | None:
        return next((field for field in self.fields if field.key == key), None)


def definition_of(fields: tuple[ComplaintFormField, ...]) -> dict:
    """The JSONB `definition` of a version."""
    return {"fields": [
        {"key": field.key, "field_type": field.field_type.value, "label_ar": field.label_ar,
         "label_en": field.label_en, "is_required": field.is_required}
        for field in fields
    ]}


def fields_of(definition: dict) -> tuple[ComplaintFormField, ...]:
    return tuple(
        ComplaintFormField(
            item["key"], ComplaintFormFieldType(item["field_type"]), item["label_ar"], item["label_en"], item["is_required"]
        )
        for item in definition["fields"]
    )
