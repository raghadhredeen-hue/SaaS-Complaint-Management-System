"""One contract, two implementations (LSP) for complaint types (D17). The SQLAlchemy run needs TEST_POSTGRESQL_ADMIN_URL."""

from uuid import uuid4

import pytest

from core_service.tenant_setup.complaint_type import ComplaintType
from core_service.tenant_setup.department import Department
from core_service.tests.in_memory_repositories.in_memory_complaint_type_repository import InMemoryComplaintTypeRepository


@pytest.fixture(params=["in_memory", pytest.param("sqlalchemy", marks=pytest.mark.requires_tenant_database)])
def stored(request):
    """(repository, a department id, a priority level id) the types can point to."""
    if request.param == "in_memory":
        return InMemoryComplaintTypeRepository(), uuid4(), uuid4()
    from core_service.repositories.tenant_setup.complaint_type_repository import SqlAlchemyComplaintTypeRepository
    from core_service.repositories.tenant_setup.department_repository import SqlAlchemyDepartmentRepository
    from core_service.repositories.tenant_setup.priority_level_repository import SqlAlchemyPriorityLevelRepository

    session = request.getfixturevalue("tenant_database_session")
    department = Department(uuid4(), "البطاقات", "Cards", "", True)
    SqlAlchemyDepartmentRepository(session).save_department(department)
    level_id = SqlAlchemyPriorityLevelRepository(session).list_active_priority_levels()[0].priority_level_id
    return SqlAlchemyComplaintTypeRepository(session), department.department_id, level_id


def _type(department_id, level_id, name_en: str, is_active: bool = True) -> ComplaintType:
    return ComplaintType(uuid4(), department_id, f"{name_en} ع", name_en, level_id, is_active)


def test_saved_types_are_read_back_active_first_then_by_name(stored) -> None:
    repository, department_id, level_id = stored
    for item in (_type(department_id, level_id, "Zeta"), _type(department_id, level_id, "Alpha", False),
                 _type(department_id, level_id, "Beta")):
        repository.save_complaint_type(item)

    assert [item.name_en for item in repository.list_all_complaint_types()] == ["Beta", "Zeta", "Alpha"]
    assert [item.name_en for item in repository.list_active_complaint_types()] == ["Beta", "Zeta"]


def test_saving_an_existing_type_updates_it(stored) -> None:
    repository, department_id, level_id = stored
    item = _type(department_id, level_id, "Card declined")
    repository.save_complaint_type(item)

    repository.save_complaint_type(ComplaintType(item.complaint_type_id, department_id, "جديد", "Card declined", level_id, False))

    assert repository.find_complaint_type(item.complaint_type_id).name_ar == "جديد"
    assert repository.list_active_complaint_types() == []


def test_an_unknown_type_is_not_found_and_locking_returns_every_type(stored) -> None:
    repository, department_id, level_id = stored
    repository.save_complaint_type(_type(department_id, level_id, "Stopped", is_active=False))

    assert repository.find_complaint_type(uuid4()) is None
    assert [item.name_en for item in repository.lock_complaint_types_for_editing()] == ["Stopped"]
