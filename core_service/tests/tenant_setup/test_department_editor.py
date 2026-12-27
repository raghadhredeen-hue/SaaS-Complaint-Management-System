"""`DepartmentEditor`: the tenant admin's departments are the complaint categories (FR-05, FR-31 merged: D3)."""

import pytest

from core_service.tenant_setup.department_editing import DepartmentEditor
from core_service.tenant_setup.tenant_setup_domain_errors import DepartmentNameTaken, DepartmentNotFound
from core_service.tests.in_memory_repositories.in_memory_department_repository import InMemoryDepartmentRepository


@pytest.fixture
def repository() -> InMemoryDepartmentRepository:
    return InMemoryDepartmentRepository()


@pytest.fixture
def editor(repository) -> DepartmentEditor:
    return DepartmentEditor(repository)


def test_a_defined_department_is_active_and_offered_to_classification(editor, repository) -> None:
    billing = editor.define_department(name_ar="الفوترة", name_en="Billing", description="فاتورة مبلغ دفع")

    assert billing.is_active
    assert repository.list_active_departments() == [billing]
    assert repository.editing_lock_count == 1  # two admins editing at once run one after the other


@pytest.mark.parametrize(("name_ar", "name_en", "language"), [("الفوترة", "Other", "ar"), ("أخرى", "  billing ", "en")])
def test_two_active_departments_cannot_share_a_name(editor, name_ar, name_en, language) -> None:
    editor.define_department(name_ar="الفوترة", name_en="Billing")

    with pytest.raises(DepartmentNameTaken) as refused:
        editor.define_department(name_ar=name_ar, name_en=name_en)
    assert refused.value.details == {"language": language}


def test_deactivating_frees_the_name_and_hides_the_department_from_classification(editor, repository) -> None:
    billing = editor.define_department(name_ar="الفوترة", name_en="Billing")

    editor.revise_department(billing.department_id, {"is_active": False})
    replacement = editor.define_department(name_ar="الفوترة", name_en="Billing")

    assert repository.list_active_departments() == [replacement]
    assert len(repository.list_all_departments()) == 2  # never deleted: complaints keep pointing to it


def test_reactivating_a_department_whose_name_was_reused_is_refused(editor) -> None:
    old = editor.define_department(name_ar="الفوترة", name_en="Billing")
    editor.revise_department(old.department_id, {"is_active": False})
    editor.define_department(name_ar="الفوترة", name_en="Billing")

    with pytest.raises(DepartmentNameTaken):
        editor.revise_department(old.department_id, {"is_active": True})


def test_only_the_fields_sent_are_changed(editor) -> None:
    billing = editor.define_department(name_ar="الفوترة", name_en="Billing", description="قديم")

    revised = editor.revise_department(billing.department_id, {"description": "فاتورة رسوم"})

    assert (revised.name_ar, revised.name_en, revised.description) == ("الفوترة", "Billing", "فاتورة رسوم")


def test_revising_an_unknown_department_is_refused(editor) -> None:
    from uuid import uuid4

    with pytest.raises(DepartmentNotFound):
        editor.revise_department(uuid4(), {"name_en": "Nothing"})
