"""`SqlAlchemyComplaintTypeRepository`: implements `ComplaintTypeReader` and `ComplaintTypeWriter` (D15, D17).

The only place that converts between `ComplaintTypeRow` and `ComplaintType`.
"""

from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from core_service.repositories.tenant_setup.complaint_type_tables import ComplaintTypeRow
from core_service.tenant_setup.complaint_type import ComplaintType, order_complaint_types_for_display


class SqlAlchemyComplaintTypeRepository:
    def __init__(self, tenant_database_session: Session) -> None:
        self._session = tenant_database_session

    def list_active_complaint_types(self) -> list[ComplaintType]:
        rows = self._session.scalars(select(ComplaintTypeRow).where(ComplaintTypeRow.is_active)).all()
        return order_complaint_types_for_display(_complaint_type_from_row(row) for row in rows)

    def list_all_complaint_types(self) -> list[ComplaintType]:
        rows = self._session.scalars(select(ComplaintTypeRow)).all()
        return order_complaint_types_for_display(_complaint_type_from_row(row) for row in rows)

    def find_complaint_type(self, complaint_type_id: UUID) -> ComplaintType | None:
        row = self._session.get(ComplaintTypeRow, complaint_type_id)
        return _complaint_type_from_row(row) if row is not None else None

    def lock_complaint_types_for_editing(self) -> list[ComplaintType]:
        # SHARE ROW EXCLUSIVE blocks other editors (and itself) but not readers.
        self._session.execute(text("LOCK TABLE complaint_types IN SHARE ROW EXCLUSIVE MODE"))
        return self.list_all_complaint_types()

    def save_complaint_type(self, complaint_type: ComplaintType) -> None:
        self._session.merge(
            ComplaintTypeRow(
                complaint_type_id=complaint_type.complaint_type_id,
                department_id=complaint_type.department_id,
                name_ar=complaint_type.name_ar,
                name_en=complaint_type.name_en,
                priority_level_id=complaint_type.priority_level_id,
                is_active=complaint_type.is_active,
            )
        )
        self._session.flush()


def _complaint_type_from_row(row: ComplaintTypeRow) -> ComplaintType:
    return ComplaintType(
        row.complaint_type_id, row.department_id, row.name_ar, row.name_en, row.priority_level_id, row.is_active
    )
