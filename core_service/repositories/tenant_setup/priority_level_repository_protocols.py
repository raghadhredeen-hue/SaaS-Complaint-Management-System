"""The interfaces that use cases depend on to read and write priority levels (D15).

Reading and writing are separate (ISP): complaint analysis only reads, and only
`PriorityLevelEditor` writes. Every implementation must pass
`tests/tenant_setup/test_priority_level_repository_contract.py` (LSP).
"""

from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from core_service.tenant_setup.priority_level import PriorityLevel


class FallbackPriorityLevelMissing(LookupError):
    """No active fallback level exists. The editor and the provisioning seed prevent this; reaching it is a data error."""


class PriorityLevelReader(Protocol):
    def list_active_priority_levels(self) -> list[PriorityLevel]:
        """Active levels, most urgent first."""
        ...

    def list_all_priority_levels(self) -> list[PriorityLevel]:
        """Active levels (most urgent first), then inactive ones."""
        ...

    def find_priority_level(self, priority_level_id: UUID) -> PriorityLevel | None: ...

    def get_fallback_priority_level(self) -> PriorityLevel:
        """Raises `FallbackPriorityLevelMissing` when there is none."""
        ...


class PriorityLevelWriter(Protocol):
    def lock_priority_levels_for_editing(self) -> list[PriorityLevel]:
        """Blocks other editors of the same tenant until the transaction ends, then returns every level."""
        ...

    def save_priority_level_set(self, priority_levels: Sequence[PriorityLevel]) -> None:
        """Inserts new levels and updates existing ones. The set is checked as a whole at commit."""
        ...
