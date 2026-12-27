"""One contract, two implementations (LSP) for departments. The SQLAlchemy run needs TEST_POSTGRESQL_ADMIN_URL."""

from uuid import uuid4

import pytest

from core_service.tenant_setup.department import Department
from core_service.tests.in_memory_repositories.in_memory_department_repository import InMemoryDepartmentRepository


@pytest.fixture(params=["in_memory", pytest.param("sqlalchemy", marks=pytest.mark.requires_tenant_database)])
def repository(request):
    if request.param == "in_memory":
        return InMemoryDepartmentRepository()
    from core_service.repositories.tenant_setup.department_repository import SqlAlchemyDepartmentRepository

    return SqlAlchemyDepartmentRepository(request.getfixturevalue("tenant_database_session"))


def _department(name_en: str, is_active: bool = True) -> Department:
    return Department(uuid4(), f"{name_en} ع", name_en, f"وصف {name_en}", is_active)


def test_saved_departments_are_read_back_active_first_then_by_name(repository) -> None:
    for department in (_department("Zeta"), _department("Alpha", is_active=False), _department("Beta")):
        repository.save_department(department)

    assert [item.name_en for item in repository.list_all_departments()] == ["Beta", "Zeta", "Alpha"]
    assert [item.name_en for item in repository.list_active_departments()] == ["Beta", "Zeta"]


def test_saving_an_existing_department_updates_it(repository) -> None:
    department = _department("Billing")
    repository.save_department(department)

    repository.save_department(Department(department.department_id, "الفوترة", "Billing", "جديد", False))

    assert repository.find_department(department.department_id).description == "جديد"
    assert repository.list_active_departments() == []


def test_an_unknown_department_is_not_found(repository) -> None:
    assert repository.find_department(uuid4()) is None


def test_locking_for_editing_returns_every_department(repository) -> None:
    repository.save_department(_department("Billing", is_active=False))

    assert [item.name_en for item in repository.lock_departments_for_editing()] == ["Billing"]
