"""`ComplaintTypeEditor`: the tenant admin's complaint types, each in a department with a priority level (D17)."""

from dataclasses import replace
from uuid import uuid4

import pytest

from core_service.tenant_setup.complaint_type_editing import ComplaintTypeEditor
from core_service.tenant_setup.department import Department
from core_service.tenant_setup.priority_level import default_priority_levels
from core_service.tenant_setup.tenant_setup_domain_errors import (
    ComplaintTypeDepartmentNotAssignable,
    ComplaintTypeNameTaken,
    ComplaintTypeNotFound,
    ComplaintTypePriorityLevelNotAssignable,
)
from core_service.tests.in_memory_repositories.in_memory_complaint_type_repository import InMemoryComplaintTypeRepository
from core_service.tests.in_memory_repositories.in_memory_department_repository import InMemoryDepartmentRepository
from core_service.tests.in_memory_repositories.in_memory_priority_level_repository import InMemoryPriorityLevelRepository

CARDS = Department(uuid4(), "البطاقات", "Cards", "", True)
LOANS = Department(uuid4(), "القروض", "Loans", "", True)
CLOSED = Department(uuid4(), "قسم موقوف", "Closed", "", False)
HIGH, MEDIUM, LOW = default_priority_levels()
STOPPED_LEVEL = replace(LOW, priority_level_id=uuid4(), name_ar="قديم", name_en="Old", is_active=False)


@pytest.fixture
def repository() -> InMemoryComplaintTypeRepository:
    return InMemoryComplaintTypeRepository()


@pytest.fixture
def editor(repository) -> ComplaintTypeEditor:
    return ComplaintTypeEditor(
        repository,
        InMemoryDepartmentRepository([CARDS, LOANS, CLOSED]),
        InMemoryPriorityLevelRepository([HIGH, MEDIUM, LOW, STOPPED_LEVEL]),
    )


def _define(editor, name_ar="رفض البطاقة عند الدفع", name_en="Card declined at payment", department=CARDS, level=MEDIUM):
    return editor.define_complaint_type(
        department_id=department.department_id, name_ar=name_ar, name_en=name_en, priority_level_id=level.priority_level_id
    )


def test_a_defined_type_is_active_in_its_department_with_its_level(editor, repository) -> None:
    declined = _define(editor)

    assert (declined.department_id, declined.priority_level_id, declined.is_active) == (
        CARDS.department_id, MEDIUM.priority_level_id, True)
    assert repository.list_active_complaint_types() == [declined]
    assert repository.editing_lock_count == 1


@pytest.mark.parametrize(("name_ar", "name_en", "language"), [
    ("رفض البطاقة عند الدفع", "Other", "ar"), ("أخرى", "  card DECLINED at payment ", "en")])
def test_two_active_types_of_one_department_cannot_share_a_name(editor, name_ar, name_en, language) -> None:
    _define(editor)

    with pytest.raises(ComplaintTypeNameTaken) as refused:
        _define(editor, name_ar=name_ar, name_en=name_en)
    assert refused.value.details == {"language": language}


def test_the_same_name_is_allowed_in_another_department(editor) -> None:
    _define(editor, name_ar="رسوم غير مبررة", name_en="Unexplained fees")

    assert _define(editor, name_ar="رسوم غير مبررة", name_en="Unexplained fees", department=LOANS).department_id == LOANS.department_id


def test_a_type_goes_only_in_an_active_department(editor) -> None:
    for department_id in (CLOSED.department_id, uuid4()):
        with pytest.raises(ComplaintTypeDepartmentNotAssignable):
            editor.define_complaint_type(
                department_id=department_id, name_ar="ن", name_en="T", priority_level_id=MEDIUM.priority_level_id)


def test_a_type_takes_only_an_active_level_of_the_tenant(editor, repository) -> None:
    for level_id in (STOPPED_LEVEL.priority_level_id, uuid4()):
        with pytest.raises(ComplaintTypePriorityLevelNotAssignable):
            editor.define_complaint_type(department_id=CARDS.department_id, name_ar="ن", name_en="T", priority_level_id=level_id)
    assert repository.list_all_complaint_types() == []


def test_revising_changes_only_what_is_sent_and_deactivating_frees_the_name(editor, repository) -> None:
    declined = _define(editor)

    raised = editor.revise_complaint_type(declined.complaint_type_id, {"priority_level_id": HIGH.priority_level_id})
    stopped = editor.revise_complaint_type(declined.complaint_type_id, {"is_active": False})
    replacement = _define(editor)

    assert (raised.priority_level_id, raised.name_en) == (HIGH.priority_level_id, declined.name_en)
    assert stopped.is_active is False
    assert repository.list_active_complaint_types() == [replacement]
    assert len(repository.list_all_complaint_types()) == 2  # never deleted: complaints keep pointing to it


def test_revising_into_an_inactive_department_or_level_is_refused(editor) -> None:
    declined = _define(editor)

    with pytest.raises(ComplaintTypeDepartmentNotAssignable):
        editor.revise_complaint_type(declined.complaint_type_id, {"department_id": CLOSED.department_id})
    with pytest.raises(ComplaintTypePriorityLevelNotAssignable):
        editor.revise_complaint_type(declined.complaint_type_id, {"priority_level_id": uuid4()})


def test_an_unknown_type_is_not_found(editor) -> None:
    with pytest.raises(ComplaintTypeNotFound):
        editor.revise_complaint_type(uuid4(), {"is_active": False})
