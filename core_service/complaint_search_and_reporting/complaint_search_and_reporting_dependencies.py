"""Wiring of complaint reading, the performance report (FR-24) and the CSV export (FR-33) (DIP).

Sprint 3 (complaint submission): complaint reading only. The performance report and the CSV export return with
Sprint 6.
"""

from core_service.repositories.complaint_lifecycle.complaint_record_repository import (
    SqlAlchemyComplaintRecordRepository,
)
from core_service.repositories.complaint_search_and_reporting.complaint_listing_query import ComplaintListingQuery
from core_service.repositories.tenant_database_session import TenantDatabaseSession


def get_complaint_listing_query(tenant_database_session: TenantDatabaseSession) -> ComplaintListingQuery:
    return ComplaintListingQuery(SqlAlchemyComplaintRecordRepository(tenant_database_session))
