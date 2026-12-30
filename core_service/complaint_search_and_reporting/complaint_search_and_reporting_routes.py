"""HTTP routes that read complaints: one page of the list and one complaint (FR-20, FR-21, FR-37), same paths for
customer and staff; the performance report (FR-24) and the CSV export (FR-33), for the tenant admin.

Sprint 5 (complaint handling): the list and one complaint, for the customer and the staff, with the staff's due date
and overdue flag in the tenant's calendar. Search, filters, the performance report and the CSV export return with
Sprint 6.
"""

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends

from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.authenticated_account_dependency import get_authenticated_account
from core_service.complaint_lifecycle.complaint_listing_criteria import ComplaintListingCriteria
from core_service.complaint_search_and_reporting.complaint_search_and_reporting_dependencies import (
    get_complaint_listing_query,
)
from core_service.complaint_search_and_reporting.complaint_search_and_reporting_schemas import (
    ComplaintForCustomerResponse,
    ComplaintForStaffResponse,
    ComplaintListingPageResponse,
    complaint_listing_criteria_from_query,
    complaint_listing_page_response_for,
    complaint_response_for,
)
from core_service.repositories.complaint_search_and_reporting.complaint_listing_query import ComplaintListingQuery
from core_service.tenant_setup.tenant_setup_dependencies import get_tenant_today

complaint_search_and_reporting_router = APIRouter()


@complaint_search_and_reporting_router.get(
    "/complaints",
    operation_id="list_complaints",
    tags=["complaints"],
    response_model=ComplaintListingPageResponse,
)
def list_complaints(
    criteria: ComplaintListingCriteria = Depends(complaint_listing_criteria_from_query),
    account: AuthenticatedAccount = Depends(get_authenticated_account),
    complaint_listing_query: ComplaintListingQuery = Depends(get_complaint_listing_query),
    tenant_today: date = Depends(get_tenant_today),
) -> ComplaintListingPageResponse:
    page = complaint_listing_query.list_complaints_visible_to(account, criteria)
    return complaint_listing_page_response_for(account, page, tenant_today)


@complaint_search_and_reporting_router.get(
    "/complaints/{complaint_id}",
    operation_id="get_complaint",
    tags=["complaints"],
    response_model=ComplaintForStaffResponse | ComplaintForCustomerResponse,
)
def get_complaint(
    complaint_id: UUID,
    account: AuthenticatedAccount = Depends(get_authenticated_account),
    complaint_listing_query: ComplaintListingQuery = Depends(get_complaint_listing_query),
    tenant_today: date = Depends(get_tenant_today),
) -> ComplaintForStaffResponse | ComplaintForCustomerResponse:
    return complaint_response_for(account, complaint_listing_query.find_complaint_visible_to(account, complaint_id), tenant_today)
