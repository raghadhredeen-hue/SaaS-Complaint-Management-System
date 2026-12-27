"""`ComplaintTypeSelection`: the complaint types a customer may choose when submitting (D17).

Selectable means an active type of an active department. Complaint submission
asks it for the chosen type, so a stopped type, a type of a stopped department or
an id of another tenant (unknown in this tenant's database) is refused.
"""

from uuid import UUID

from core_service.repositories.tenant_setup.complaint_type_repository_protocols import ComplaintTypeReader
from core_service.repositories.tenant_setup.department_repository_protocols import DepartmentReader
from core_service.tenant_setup.complaint_type import ComplaintType
from core_service.tenant_setup.tenant_setup_domain_errors import ComplaintTypeNotSelectable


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

    def selectable_complaint_type(self, complaint_type_id: UUID) -> ComplaintType:
        complaint_type = self._complaint_type_reader.find_complaint_type(complaint_type_id)
        department = self._department_reader.find_department(complaint_type.department_id) if complaint_type else None
        if complaint_type is None or not complaint_type.is_active or department is None or not department.is_active:
            raise ComplaintTypeNotSelectable(complaint_type_id)
        return complaint_type
