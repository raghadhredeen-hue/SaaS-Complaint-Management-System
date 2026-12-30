"""`ComplaintStatusTransitionListingQuery`: the status transitions of one complaint, as the calling account may see them (FR-16, FR-37).

Reading only (SRP). Who may see the complaint is decided by
`complaint_visibility_scope.py`. Staff also get the name of whoever made each
change; for a customer the names are never read. Which fields reach each
viewer is decided by the response types in `complaint_lifecycle_schemas.py`.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from uuid import UUID

from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityCheck
from core_service.complaint_lifecycle.complaint_status_transition import ComplaintStatusTransition
from core_service.repositories.authentication.user_account_repository_protocols import AccountDisplayNameReader
from core_service.repositories.complaint_lifecycle.complaint_status_transition_repository_protocols import (
    ComplaintStatusTransitionReader,
)


@dataclass(frozen=True, slots=True)
class VisibleComplaintStatusTransitions:
    transitions: list[ComplaintStatusTransition]
    viewer_is_customer: bool
    changed_by_display_names: Mapping[UUID, str] = field(default_factory=dict)


class ComplaintStatusTransitionListingQuery:
    def __init__(
        self,
        complaint_visibility_check: ComplaintVisibilityCheck,
        complaint_status_transition_reader: ComplaintStatusTransitionReader,
        account_display_name_reader: AccountDisplayNameReader,
    ) -> None:
        self._complaint_visibility_check = complaint_visibility_check
        self._complaint_status_transition_reader = complaint_status_transition_reader
        self._account_display_name_reader = account_display_name_reader

    def list_transitions_visible_to(self, account: AuthenticatedAccount, complaint_id: UUID) -> VisibleComplaintStatusTransitions:
        self._complaint_visibility_check.ensure_account_may_view_complaint(account, complaint_id)

        transitions = self._complaint_status_transition_reader.list_transitions_of_complaint(complaint_id)
        if account.is_customer:
            return VisibleComplaintStatusTransitions(transitions, viewer_is_customer=True)
        display_names = self._account_display_name_reader.display_names_of(
            {transition.changed_by_account_id for transition in transitions}
        )
        return VisibleComplaintStatusTransitions(transitions, viewer_is_customer=False, changed_by_display_names=display_names)
