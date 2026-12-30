"""Request and response shapes (DTOs) of complaint reading. The customer type has fewer fields (ISP).

A customer never receives the department, the priority level or their states, the extracted
details (FR-40) or the possible duplicate: those fields do not exist in `ComplaintForCustomerResponse`.
`complaint_listing_criteria_from_query` reads search, filters, order and page from the query string;
the CSV export (FR-33) reads the same search, filters and order with `complaint_filter_criteria_from_query`.

Sprint 5 (complaint handling): the customer's and the staff's responses and lists, with their order and page; the
staff's response carries the department, the priority level and their states (FR-12 to FR-14), the extracted
details (FR-40), the possible duplicate, the assignee (FR-17), the due date and being overdue (FR-34). Search,
filters, the performance report and the CSV export return with Sprint 6.
"""

from datetime import date, datetime
from uuid import UUID

from fastapi import Query
from pydantic import BaseModel

from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.complaint_lifecycle.complaint_enums import (
    ComplaintStatus,
    DepartmentRoutingState,
    PriorityAssignmentState,
)
from core_service.complaint_lifecycle.complaint_listing_criteria import (
    ComplaintListingCriteria,
    ComplaintListingOrder,
    ComplaintListingPage,
)
from core_service.complaint_lifecycle.complaint_summary import ComplaintExtractedDetailKind, ComplaintSummary


class ComplaintForCustomerResponse(BaseModel):
    complaint_id: UUID
    reference_number: str
    complaint_title: str
    complaint_description: str
    status: ComplaintStatus
    resolution_summary: str | None
    submitted_at: datetime


class ExtractedComplaintDetailResponse(BaseModel):
    detail_kind: ComplaintExtractedDetailKind
    detail_text: str


class PossibleDuplicateOfResponse(BaseModel):
    complaint_id: UUID
    reference_number: str


class ComplaintForStaffResponse(ComplaintForCustomerResponse):
    customer_account_id: UUID
    department_routing_state: DepartmentRoutingState
    department_id: UUID | None
    priority_assignment_state: PriorityAssignmentState
    priority_level_id: UUID | None
    assigned_employee_account_id: UUID | None
    due_date: date | None  # FR-34: the staff only
    is_overdue: bool = False  # past its due date in the tenant's calendar, and not resolved or closed
    # FR-40: null until an analysis with the extraction step arrives; empty when it found nothing.
    extracted_complaint_details: list[ExtractedComplaintDetailResponse] | None = None
    possible_duplicate_of: PossibleDuplicateOfResponse | None = None  # an earlier, similar complaint of the same customer
    complaint_type_id: UUID | None = None  # D17: the type the customer chose, if any


def complaint_response_for(
    account: AuthenticatedAccount, summary: ComplaintSummary, tenant_today: date
) -> ComplaintForStaffResponse | ComplaintForCustomerResponse:
    if account.is_customer:
        return ComplaintForCustomerResponse.model_validate(summary, from_attributes=True)
    response = ComplaintForStaffResponse.model_validate(summary, from_attributes=True)
    return response.model_copy(update={"is_overdue": summary.is_overdue_on(tenant_today)})


class ComplaintListingPageResponse(BaseModel):
    complaints: list[ComplaintForStaffResponse] | list[ComplaintForCustomerResponse]
    total_count: int
    page_number: int
    page_size: int


def complaint_listing_page_response_for(
    account: AuthenticatedAccount, page: ComplaintListingPage, tenant_today: date
) -> ComplaintListingPageResponse:
    return ComplaintListingPageResponse(
        complaints=[complaint_response_for(account, summary, tenant_today) for summary in page.complaints],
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
