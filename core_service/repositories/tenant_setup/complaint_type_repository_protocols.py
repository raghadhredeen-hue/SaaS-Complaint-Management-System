"""The interfaces that use cases depend on to read and write complaint types (D15, D17).

Reading and writing are separate (ISP): submission and selection only read, and
only `ComplaintTypeEditor` writes. Every implementation must pass
`tests/tenant_setup/test_complaint_type_repository_contract.py` (LSP).
"""

from typing import Protocol
from uuid import UUID

from core_service.tenant_setup.complaint_type import ComplaintType


class ComplaintTypeReader(Protocol):
    def list_active_complaint_types(self) -> list[ComplaintType]: ...

    def list_all_complaint_types(self) -> list[ComplaintType]:
        """Active types, then inactive ones."""
        ...

    def find_complaint_type(self, complaint_type_id: UUID) -> ComplaintType | None: ...


class ComplaintTypeWriter(Protocol):
    def lock_complaint_types_for_editing(self) -> list[ComplaintType]:
        """Blocks other editors of the same tenant until the transaction ends, then returns every type."""
        ...

    def save_complaint_type(self, complaint_type: ComplaintType) -> None:
        """Inserts a new type or updates an existing one."""
        ...
