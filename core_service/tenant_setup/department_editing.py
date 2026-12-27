"""`DepartmentEditor`: the tenant admin defines, revises, deactivates and reactivates departments (FR-05).

A department is never deleted: complaints keep pointing to it, and a
deactivated department is no longer offered to the classifier or to manual
routing. Two active departments cannot share a name in the same language
(compared without case and extra spaces); a unique index backs this rule in
the database in case two requests race.
"""

from dataclasses import replace
from uuid import UUID, uuid4

from core_service.repositories.tenant_setup.department_repository_protocols import DepartmentWriter
from core_service.tenant_setup.department import Department, DepartmentChanges
from core_service.tenant_setup.tenant_setup_domain_errors import DepartmentNameTaken, DepartmentNotFound


class DepartmentEditor:
    def __init__(self, department_writer: DepartmentWriter) -> None:
        self._department_writer = department_writer

    def define_department(self, *, name_ar: str, name_en: str, description: str = "") -> Department:
        current_departments = self._department_writer.lock_departments_for_editing()
        new_department = Department(uuid4(), name_ar, name_en, description, is_active=True)
        _ensure_active_names_are_free(new_department, current_departments)
        self._department_writer.save_department(new_department)
        return new_department

    def revise_department(self, department_id: UUID, changes: DepartmentChanges) -> Department:
        current_departments = self._department_writer.lock_departments_for_editing()
        target = next((item for item in current_departments if item.department_id == department_id), None)
        if target is None:
            raise DepartmentNotFound(department_id)
        revised = replace(target, **changes)
        _ensure_active_names_are_free(revised, current_departments)
        self._department_writer.save_department(revised)
        return revised


def _comparable(name: str) -> str:
    return " ".join(name.split()).casefold()


def _ensure_active_names_are_free(candidate: Department, current_departments: list[Department]) -> None:
    if not candidate.is_active:
        return
    others = [item for item in current_departments if item.is_active and item.department_id != candidate.department_id]
    for language, candidate_name in (("ar", candidate.name_ar), ("en", candidate.name_en)):
        taken = {_comparable(item.name_ar if language == "ar" else item.name_en) for item in others}
        if _comparable(candidate_name) in taken:
            raise DepartmentNameTaken(language)
