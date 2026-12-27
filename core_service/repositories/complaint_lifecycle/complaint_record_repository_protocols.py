"""Small interfaces on the `complaints` row, one per writer or reader (ISP, D15).

Sprint 1 (account management): only `UnclosedAssignedComplaintCounter`, which an employee's deactivation reads
(FR-06) and which a stub answers until Sprint 5. The writers and readers of the complaint row return with the
sprints that use them (3 to 6).
"""

from typing import Protocol
from uuid import UUID


class UnclosedAssignedComplaintCounter(Protocol):
    def count_unclosed_complaints_assigned_to(self, employee_account_id: UUID) -> int:
        """Its assigned complaints that are new, in progress or resolved (an employee's deactivation, FR-06)."""
        ...
