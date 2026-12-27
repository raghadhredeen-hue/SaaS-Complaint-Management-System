"""In-memory implementation of `DepartmentReader` and `DepartmentWriter`; passes the same contract test (LSP)."""

from collections.abc import Iterable
from uuid import UUID

from core_service.tenant_setup.department import Department, order_departments_for_display


class InMemoryDepartmentRepository:
    def __init__(self, departments: Iterable[Department] = ()) -> None:
        self._departments_by_id = {department.department_id: department for department in departments}
        self.editing_lock_count = 0

    def list_active_departments(self) -> list[Department]:
        return order_departments_for_display(item for item in self._departments_by_id.values() if item.is_active)

    def list_all_departments(self) -> list[Department]:
        return order_departments_for_display(self._departments_by_id.values())

    def find_department(self, department_id: UUID) -> Department | None:
        return self._departments_by_id.get(department_id)

    def lock_departments_for_editing(self) -> list[Department]:
        self.editing_lock_count += 1
        return self.list_all_departments()

    def save_department(self, department: Department) -> None:
        self._departments_by_id[department.department_id] = department
