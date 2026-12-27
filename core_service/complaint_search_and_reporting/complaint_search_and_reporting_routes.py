"""HTTP routes that read complaints: one page of the list and one complaint (FR-20, FR-21, FR-37), same paths for
customer and staff; the performance report (FR-24) and the CSV export (FR-33), for the tenant admin.

Sprint 3 (complaint submission): the customer's list and one of their complaints (FR-37). The staff's reading
returns with the complaint handling (Sprint 5); search, filters, the performance report and the CSV export with
Sprint 6.
"""

from uuid import UUID

from fastapi import APIRouter, Depends

from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.authenticated_account_dependency import require_customer_account
from core_service.complaint_lifecycle.complaint_listing_criteria import ComplaintListingCriteria
from core_service.complaint_search_and_reporting.complaint_search_and_reporting_dependencies import (
    get_complaint_listing_query,
)
from core_service.complaint_search_and_reporting.complaint_search_and_reporting_schemas import (
    ComplaintForCustomerResponse,
    ComplaintListingPageResponse,
    complaint_listing_criteria_from_query,
    complaint_listing_page_response_for,
    complaint_response_for,
)
from core_service.repositories.complaint_search_and_reporting.complaint_listing_query import ComplaintListingQuery

complaint_search_and_reporting_router = APIRouter()


@complaint_search_and_reporting_router.get(
    "/complaints",
    operation_id="list_complaints",
    tags=["complaints"],
    response_model=ComplaintListingPageResponse,
)
def list_complaints(
    criteria: ComplaintListingCriteria = Depends(complaint_listing_criteria_from_query),
    account: AuthenticatedAccount = Depends(require_customer_account),
    complaint_listing_query: ComplaintListingQuery = Depends(get_complaint_listing_query),
) -> ComplaintListingPageResponse:
    return complaint_listing_page_response_for(complaint_listing_query.list_complaints_visible_to(account, criteria))


@complaint_search_and_reporting_router.get(
    "/complaints/{complaint_id}",
    operation_id="get_complaint",
    tags=["complaints"],
    response_model=ComplaintForCustomerResponse,
)
def get_complaint(
    complaint_id: UUID,
    account: AuthenticatedAccount = Depends(require_customer_account),
    complaint_listing_query: ComplaintListingQuery = Depends(get_complaint_listing_query),
) -> ComplaintForCustomerResponse:
    return complaint_response_for(complaint_listing_query.find_complaint_visible_to(account, complaint_id))
