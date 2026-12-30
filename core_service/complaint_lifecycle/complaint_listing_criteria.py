"""`ComplaintListingCriteria` and `ComplaintListingPage`: which page of the complaints list to read (FR-20, FR-21).

Search, filters, order and page apply inside the visibility scope
(`complaint_visibility_scope.py`), never instead of it: an employee searches
only the complaints assigned to them.

Sprint 3 (complaint submission): the order and the page of the customer's list (FR-37). Search and filters return
with complaint search (Sprint 6).
"""

from dataclasses import dataclass
from enum import StrEnum
from typing import Final

from core_service.complaint_lifecycle.complaint_summary import ComplaintSummary

COMPLAINT_LISTING_PAGE_SIZE: Final = 20


class ComplaintListingOrder(StrEnum):
    NEWEST_FIRST = "newest_first"
    OLDEST_FIRST = "oldest_first"


@dataclass(frozen=True, slots=True)
class ComplaintListingCriteria:
    order: ComplaintListingOrder = ComplaintListingOrder.NEWEST_FIRST
    page_number: int = 1

    @property
    def first_row_index(self) -> int:
        return (self.page_number - 1) * COMPLAINT_LISTING_PAGE_SIZE


@dataclass(frozen=True, slots=True)
class ComplaintListingPage:
    complaints: list[ComplaintSummary]
    total_count: int  # every complaint that matches, on all pages
    page_number: int
    page_size: int = COMPLAINT_LISTING_PAGE_SIZE
