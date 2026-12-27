"""In-memory implementation of `ComplaintTypeReader` and `ComplaintTypeWriter`; passes the same contract test (LSP)."""

from collections.abc import Iterable
from uuid import UUID

from core_service.tenant_setup.complaint_type import ComplaintType, order_complaint_types_for_display


class InMemoryComplaintTypeRepository:
    def __init__(self, complaint_types: Iterable[ComplaintType] = ()) -> None:
        self._types_by_id = {item.complaint_type_id: item for item in complaint_types}
        self.editing_lock_count = 0

    def list_active_complaint_types(self) -> list[ComplaintType]:
        return order_complaint_types_for_display(item for item in self._types_by_id.values() if item.is_active)

    def list_all_complaint_types(self) -> list[ComplaintType]:
        return order_complaint_types_for_display(self._types_by_id.values())

    def find_complaint_type(self, complaint_type_id: UUID) -> ComplaintType | None:
        return self._types_by_id.get(complaint_type_id)

    def lock_complaint_types_for_editing(self) -> list[ComplaintType]:
        self.editing_lock_count += 1
        return self.list_all_complaint_types()

    def save_complaint_type(self, complaint_type: ComplaintType) -> None:
        self._types_by_id[complaint_type.complaint_type_id] = complaint_type
