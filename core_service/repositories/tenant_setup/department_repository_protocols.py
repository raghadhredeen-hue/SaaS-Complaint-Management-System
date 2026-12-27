"""The interfaces that use cases depend on to read and write departments (D15).

Reading and writing are separate (ISP): analysis and routing only read, and
only `DepartmentEditor` writes. Every implementation must pass
`tests/tenant_setup/test_department_repository_contract.py` (LSP).
"""

from typing import Protocol
from uuid import UUID

from core_service.tenant_setup.department import Department


class DepartmentReader(Protocol):
    def list_active_departments(self) -> list[Department]: ...

    def list_all_departments(self) -> list[Department]:
        """Active departments, then inactive ones."""
        ...

    def find_department(self, department_id: UUID) -> Department | None: ...


class DepartmentWriter(Protocol):
    def lock_departments_for_editing(self) -> list[Department]:
        """Blocks other editors of the same tenant until the transaction ends, then returns every department."""
        ...

    def save_department(self, department: Department) -> None:
        """Inserts a new department or updates an existing one."""
        ...
