"""`ComplaintTypeEditor`: the tenant admin defines, revises, deactivates and reactivates complaint types (D17).

An active type sits in an active department and carries an active priority level
of the tenant. Two active types of the same department cannot share a name in the
same language (compared without case and extra spaces); the same name may exist
in another department. A unique index backs this rule in case two requests race.
"""

from dataclasses import replace
from uuid import UUID, uuid4

from core_service.repositories.tenant_setup.complaint_type_repository_protocols import ComplaintTypeWriter
from core_service.repositories.tenant_setup.department_repository_protocols import DepartmentReader
from core_service.repositories.tenant_setup.priority_level_repository_protocols import PriorityLevelReader
from core_service.tenant_setup.complaint_type import ComplaintType, ComplaintTypeChanges
from core_service.tenant_setup.tenant_setup_domain_errors import (
    ComplaintTypeDepartmentNotAssignable,
    ComplaintTypeNameTaken,
    ComplaintTypeNotFound,
    ComplaintTypePriorityLevelNotAssignable,
)


class ComplaintTypeEditor:
    def __init__(
        self,
        complaint_type_writer: ComplaintTypeWriter,
        department_reader: DepartmentReader,
        priority_level_reader: PriorityLevelReader,
    ) -> None:
        self._complaint_type_writer = complaint_type_writer
        self._department_reader = department_reader
        self._priority_level_reader = priority_level_reader

    def define_complaint_type(
        self, *, department_id: UUID, name_ar: str, name_en: str, priority_level_id: UUID
    ) -> ComplaintType:
        current_types = self._complaint_type_writer.lock_complaint_types_for_editing()
        new_type = ComplaintType(uuid4(), department_id, name_ar, name_en, priority_level_id, is_active=True)
        self._ensure_assignable(new_type, current_types)
        self._complaint_type_writer.save_complaint_type(new_type)
        return new_type

    def revise_complaint_type(self, complaint_type_id: UUID, changes: ComplaintTypeChanges) -> ComplaintType:
        current_types = self._complaint_type_writer.lock_complaint_types_for_editing()
        target = next((item for item in current_types if item.complaint_type_id == complaint_type_id), None)
        if target is None:
            raise ComplaintTypeNotFound(complaint_type_id)
        revised = replace(target, **changes)
        self._ensure_assignable(revised, current_types)
        self._complaint_type_writer.save_complaint_type(revised)
        return revised

    def _ensure_assignable(self, candidate: ComplaintType, current_types: list[ComplaintType]) -> None:
        """An inactive type keeps whatever it pointed to; an active one needs an active department and level."""
        if not candidate.is_active:
            return
        department = self._department_reader.find_department(candidate.department_id)
        if department is None or not department.is_active:
            raise ComplaintTypeDepartmentNotAssignable(candidate.department_id)
        level = self._priority_level_reader.find_priority_level(candidate.priority_level_id)
        if level is None or not level.is_active:
            raise ComplaintTypePriorityLevelNotAssignable(candidate.priority_level_id)
        _ensure_active_names_are_free(candidate, current_types)


def _comparable(name: str) -> str:
    return " ".join(name.split()).casefold()


def _ensure_active_names_are_free(candidate: ComplaintType, current_types: list[ComplaintType]) -> None:
    others = [
        item for item in current_types
        if item.is_active and item.department_id == candidate.department_id
        and item.complaint_type_id != candidate.complaint_type_id
    ]
    for language, candidate_name in (("ar", candidate.name_ar), ("en", candidate.name_en)):
        taken = {_comparable(item.name_ar if language == "ar" else item.name_en) for item in others}
        if _comparable(candidate_name) in taken:
            raise ComplaintTypeNameTaken(language)
