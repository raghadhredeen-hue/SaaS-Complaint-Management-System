"""`ComplaintStatusTransitionListingQuery`: the status transitions of one complaint, as the calling account may see them (FR-16, FR-37).

Reading only (SRP). Who may see the complaint is decided by
`complaint_visibility_scope.py`. Which fields reach each viewer is decided by the
response types in `complaint_lifecycle_schemas.py`.

Sprint 3 (complaint submission): the customer's timeline only (FR-37). The staff's, with the name of whoever made
each change, returns with the complaint handling (Sprint 5).
"""

from uuid import UUID

from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityCheck
from core_service.complaint_lifecycle.complaint_status_transition import ComplaintStatusTransition
from core_service.repositories.complaint_lifecycle.complaint_status_transition_repository_protocols import (
    ComplaintStatusTransitionReader,
)


class ComplaintStatusTransitionListingQuery:
    def __init__(
        self,
        complaint_visibility_check: ComplaintVisibilityCheck,
        complaint_status_transition_reader: ComplaintStatusTransitionReader,
    ) -> None:
        self._complaint_visibility_check = complaint_visibility_check
        self._complaint_status_transition_reader = complaint_status_transition_reader

    def list_transitions_visible_to(self, account: AuthenticatedAccount, complaint_id: UUID) -> list[ComplaintStatusTransition]:
        self._complaint_visibility_check.ensure_account_may_view_complaint(account, complaint_id)
        return self._complaint_status_transition_reader.list_transitions_of_complaint(complaint_id)
