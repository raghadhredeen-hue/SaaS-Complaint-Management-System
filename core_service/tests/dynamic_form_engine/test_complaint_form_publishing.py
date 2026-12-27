"""FR-09: each save of the form publishes a new version and archives the previous one; keys and types stay."""

from datetime import UTC, datetime
from itertools import count
from uuid import uuid4

import pytest

from core_service.complaint_api.complaint_api_domain_errors import ComplaintFormDefinitionInvalid
from core_service.dynamic_form_engine.complaint_form_publishing import (
    ComplaintFormFieldChanges,
    ComplaintFormPublishing,
)
from core_service.dynamic_form_engine.complaint_form_version import (
    MAXIMUM_COMPLAINT_FORM_FIELDS,
    ComplaintFormFieldType as Type,
    ComplaintFormVersionStatus as Status,
)
from core_service.tests.in_memory_repositories.in_memory_complaint_form_version_repository import (
    InMemoryComplaintFormVersionRepository,
)

ADMIN_ID = uuid4()
NOW = datetime(2026, 11, 25, 9, 0, tzinfo=UTC)


class Setting:
    def __init__(self) -> None:
        self.versions = InMemoryComplaintFormVersionRepository()
        keys = (f"field_{number}" for number in count(1))
        self.publishing = ComplaintFormPublishing(self.versions, self.versions, lambda: NOW, new_field_key=lambda: next(keys))

    def publish(self, *fields):
        return self.publishing.publish_complaint_form(list(fields), ADMIN_ID)


def _new(label: str, field_type=Type.TEXT, is_required=False, key=None) -> ComplaintFormFieldChanges:
    return ComplaintFormFieldChanges(key, field_type, f"  {label}  ", f"{label} (en)", is_required)


@pytest.fixture
def setting() -> Setting:
    return Setting()


def test_without_a_saved_form_there_is_none(setting) -> None:
    assert setting.publishing.published_complaint_form() is None


def test_the_first_save_publishes_version_1_with_new_keys(setting) -> None:
    version = setting.publish(_new("رقم الحساب", is_required=True), _new("المبلغ", Type.NUMBER))

    assert (version.version_number, version.status, version.published_at, version.published_by_account_id) == (
        1, Status.PUBLISHED, NOW, ADMIN_ID,
    )
    assert [(f.key, f.field_type, f.label_ar, f.is_required) for f in version.fields] == [
        ("field_1", Type.TEXT, "رقم الحساب", True), ("field_2", Type.NUMBER, "المبلغ", False),
    ]
    assert setting.publishing.published_complaint_form() == version
    assert setting.versions.publishing_lock_count == 1


def test_a_new_save_archives_the_previous_version_and_keeps_its_keys(setting) -> None:
    first = setting.publish(_new("رقم الحساب"), _new("المبلغ", Type.NUMBER))

    second = setting.publish(
        _new("المبلغ بالليرة", Type.NUMBER, key="field_2"), _new("رقم الحساب", is_required=True, key="field_1"),
        _new("تاريخ الحادثة", Type.DATE),
    )

    assert second.version_number == 2
    assert [(f.key, f.label_ar) for f in second.fields] == [
        ("field_2", "المبلغ بالليرة"), ("field_1", "رقم الحساب"), ("field_3", "تاريخ الحادثة"),
    ]
    assert setting.versions.versions[first.complaint_form_version_id].status is Status.ARCHIVED
    assert setting.versions.versions[first.complaint_form_version_id].fields == first.fields


def test_saving_the_same_fields_publishes_nothing(setting) -> None:
    first = setting.publish(_new("رقم الحساب"))

    again = setting.publish(_new("رقم الحساب", key="field_1"))

    assert again == first and len(setting.versions.versions) == 1


def test_removing_every_field_publishes_an_empty_form(setting) -> None:
    setting.publish(_new("رقم الحساب"))

    emptied = setting.publish()

    assert (emptied.version_number, emptied.fields) == (2, ())


def test_saving_no_fields_before_any_form_publishes_nothing(setting) -> None:
    assert setting.publish() is None and setting.versions.versions == {}


@pytest.mark.parametrize(("fields", "reason"), [
    ([_new("س", key="field_9")], "unknown_field_key"),
    ([_new("س", key="field_1"), _new("ص", key="field_1")], "duplicate_field_key"),
    ([_new("س", Type.DATE, key="field_1")], "field_type_changed"),
    ([_new(f"حقل {n}") for n in range(MAXIMUM_COMPLAINT_FORM_FIELDS + 1)], "too_many_fields"),
], ids=["a key not in the form", "a key twice", "a type changed", "too many fields"])
def test_a_form_breaking_a_rule_is_refused_and_nothing_changes(setting, fields, reason) -> None:
    first = setting.publish(_new("رقم الحساب"))

    with pytest.raises(ComplaintFormDefinitionInvalid) as raised:
        setting.publish(*fields)

    assert raised.value.details["reason"] == reason
    assert setting.publishing.published_complaint_form() == first
