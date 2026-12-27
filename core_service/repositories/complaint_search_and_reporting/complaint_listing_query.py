"""`ComplaintListingQuery`: the complaints the calling account may see, as a page or one by one (FR-20, FR-21, FR-37).

Reading only. Which complaints are visible is decided by
`complaint_visibility_scope.py`; search, filters, order and page narrow that
scope (`complaint_listing_criteria.py`); which fields each viewer receives is
decided by the response types. A customer never receives the department or the
priority level, so filtering by them is refused (it would reveal them).

Sprint 3 (complaint submission): the order and the page only. Search and filters, and refusing a customer's
filter by department or priority level, return with complaint search (Sprint 6).
"""

from uuid import UUID

from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.complaint_visibility_scope import (
    ensure_account_may_view_complaint,
    visibility_scope_of,
)
from core_service.complaint_lifecycle.complaint_domain_errors import ComplaintNotFound
from core_service.complaint_lifecycle.complaint_listing_criteria import ComplaintListingCriteria, ComplaintListingPage
from core_service.complaint_lifecycle.complaint_summary import ComplaintSummary
from core_service.repositories.complaint_lifecycle.complaint_record_repository_protocols import ComplaintSummaryReader


class ComplaintListingQuery:
    def __init__(self, complaint_summary_reader: ComplaintSummaryReader) -> None:
        self._complaint_summary_reader = complaint_summary_reader

    def list_complaints_visible_to(
        self, account: AuthenticatedAccount, criteria: ComplaintListingCriteria
    ) -> ComplaintListingPage:
        return self._complaint_summary_reader.list_complaint_summaries(visibility_scope_of(account), criteria)

    def find_complaint_visible_to(self, account: AuthenticatedAccount, complaint_id: UUID) -> ComplaintSummary:
        summary = self._complaint_summary_reader.find_complaint_summary(complaint_id)
        if summary is None:
            raise ComplaintNotFound(complaint_id)
        ensure_account_may_view_complaint(account, summary.visibility_facts)
        return summary
