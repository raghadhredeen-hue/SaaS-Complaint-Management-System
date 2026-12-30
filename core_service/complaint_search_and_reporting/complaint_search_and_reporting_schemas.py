"""Request and response shapes (DTOs) of complaint reading. The customer type has fewer fields (ISP).

A customer never receives the department, the priority level or their states, the extracted
details (FR-40) or the possible duplicate: those fields do not exist in `ComplaintForCustomerResponse`.
`complaint_listing_criteria_from_query` reads search, filters, order and page from the query string;
the CSV export (FR-33) reads the same search, filters and order with `complaint_filter_criteria_from_query`.

Sprint 3 (complaint submission): the customer's response and list, with their order and page (FR-37). The staff's
response returns with the complaint handling (Sprint 5); search, filters, the performance report and the CSV export
with Sprint 6.
"""

from datetime import datetime
from uuid import UUID

from fastapi import Query
from pydantic import BaseModel

from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.complaint_lifecycle.complaint_listing_criteria import (
    ComplaintListingCriteria,
    ComplaintListingOrder,
    ComplaintListingPage,
)
from core_service.complaint_lifecycle.complaint_summary import ComplaintSummary


class ComplaintForCustomerResponse(BaseModel):
    complaint_id: UUID
    reference_number: str
    complaint_title: str
    complaint_description: str
    status: ComplaintStatus
    resolution_summary: str | None
    submitted_at: datetime


def complaint_response_for(summary: ComplaintSummary) -> ComplaintForCustomerResponse:
    return ComplaintForCustomerResponse.model_validate(summary, from_attributes=True)


class ComplaintListingPageResponse(BaseModel):
    complaints: list[ComplaintForCustomerResponse]
    total_count: int
    page_number: int
    page_size: int


def complaint_listing_page_response_for(page: ComplaintListingPage) -> ComplaintListingPageResponse:
    return ComplaintListingPageResponse(
        complaints=[complaint_response_for(summary) for summary in page.complaints],
        total_count=page.total_count,
        page_number=page.page_number,
        page_size=page.page_size,
    )


def complaint_listing_criteria_from_query(
    order: ComplaintListingOrder | None = Query(None, description="newest_first when not given."),
    page_number: int = Query(1, ge=1),
) -> ComplaintListingCriteria:
    # `order` has no default in the schema: the generated TypeScript client cannot hold an enum default.
    return ComplaintListingCriteria(order or ComplaintListingOrder.NEWEST_FIRST, page_number)
