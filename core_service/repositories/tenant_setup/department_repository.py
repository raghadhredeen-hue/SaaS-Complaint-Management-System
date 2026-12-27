"""`SqlAlchemyDepartmentRepository`: implements `DepartmentReader` and `DepartmentWriter` (D15).

The only place that converts between `DepartmentRow` and `Department`.
"""

from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from core_service.repositories.tenant_setup.department_tables import DepartmentRow
from core_service.tenant_setup.department import Department, order_departments_for_display


class SqlAlchemyDepartmentRepository:
    def __init__(self, tenant_database_session: Session) -> None:
        self._session = tenant_database_session

    def list_active_departments(self) -> list[Department]:
        rows = self._session.scalars(select(DepartmentRow).where(DepartmentRow.is_active)).all()
        return order_departments_for_display(_department_from_row(row) for row in rows)

    def list_all_departments(self) -> list[Department]:
        rows = self._session.scalars(select(DepartmentRow)).all()
        return order_departments_for_display(_department_from_row(row) for row in rows)

    def find_department(self, department_id: UUID) -> Department | None:
        row = self._session.get(DepartmentRow, department_id)
        return _department_from_row(row) if row is not None else None

    def lock_departments_for_editing(self) -> list[Department]:
        # SHARE ROW EXCLUSIVE blocks other editors (and itself) but not readers.
        self._session.execute(text("LOCK TABLE departments IN SHARE ROW EXCLUSIVE MODE"))
        return self.list_all_departments()

    def save_department(self, department: Department) -> None:
        self._session.merge(
            DepartmentRow(
                department_id=department.department_id,
                name_ar=department.name_ar,
                name_en=department.name_en,
                description=department.description,
                is_active=department.is_active,
            )
        )
        self._session.flush()


def _department_from_row(row: DepartmentRow) -> Department:
    return Department(row.department_id, row.name_ar, row.name_en, row.description, row.is_active)
