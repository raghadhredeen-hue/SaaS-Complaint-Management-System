"""`ComplaintTypeSelection`: the complaint types a customer may choose when submitting (D17).

Selectable means an active type of an active department. Complaint submission
asks it for the chosen type, so a stopped type, a type of a stopped department or
an id of another tenant (unknown in this tenant's database) is refused.

Sprint 2 (platform administration and tenant setup): listing the selectable types. Checking the type a customer
chose (`selectable_complaint_type`) returns with complaint submission (Sprint 3).
"""

from core_service.repositories.tenant_setup.complaint_type_repository_protocols import ComplaintTypeReader
from core_service.repositories.tenant_setup.department_repository_protocols import DepartmentReader
from core_service.tenant_setup.complaint_type import ComplaintType


class ComplaintTypeSelection:
    def __init__(self, complaint_type_reader: ComplaintTypeReader, department_reader: DepartmentReader) -> None:
        self._complaint_type_reader = complaint_type_reader
        self._department_reader = department_reader

    def list_selectable_complaint_types(self) -> list[ComplaintType]:
        active_department_ids = {department.department_id for department in self._department_reader.list_active_departments()}
        return [
            item for item in self._complaint_type_reader.list_active_complaint_types()
            if item.department_id in active_department_ids
        ]
