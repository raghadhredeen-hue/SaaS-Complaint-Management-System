"""D17: the staff see the complaint type the customer chose; the customer's own view stays as it was."""

from datetime import date
from uuid import uuid4

from core_service.authentication.account_type import AccountType
from core_service.complaint_search_and_reporting.complaint_search_and_reporting_schemas import (
    ComplaintForStaffResponse,
    complaint_response_for,
)
from core_service.tests.http_test_application import account_with
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import (
    InMemoryComplaintRecordRepository,
    _summary_of,
)


def test_the_staff_see_the_chosen_type_and_none_when_there_is_none() -> None:
    complaints = InMemoryComplaintRecordRepository()
    complaint_type_id = uuid4()
    typed = _summary_of(complaints.add_complaint(complaint_type_id=complaint_type_id))
    untyped = _summary_of(complaints.add_complaint())

    staff = complaint_response_for(account_with(AccountType.TENANT_EMPLOYEE), typed, date(2026, 12, 13))
    customer = complaint_response_for(account_with(AccountType.CUSTOMER), typed, date(2026, 12, 13))

    assert isinstance(staff, ComplaintForStaffResponse) and staff.complaint_type_id == complaint_type_id
    assert "complaint_type_id" not in customer.model_dump()
    assert complaint_response_for(account_with(AccountType.TENANT_ADMIN), untyped, date(2026, 12, 13)).complaint_type_id is None
