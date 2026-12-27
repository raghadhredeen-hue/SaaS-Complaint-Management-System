"""`ComplaintTypeSelection`: the types a customer may choose are the active types of active departments (D17).

Sprint 2 (platform administration and tenant setup): the list only; checking the chosen type at submission, and
its tests, return with Sprint 3.
"""

from uuid import uuid4

import pytest

from core_service.tenant_setup.complaint_type import ComplaintType
from core_service.tenant_setup.complaint_type_selection import ComplaintTypeSelection
from core_service.tenant_setup.department import Department
from core_service.tests.in_memory_repositories.in_memory_complaint_type_repository import InMemoryComplaintTypeRepository
from core_service.tests.in_memory_repositories.in_memory_department_repository import InMemoryDepartmentRepository

CARDS = Department(uuid4(), "البطاقات", "Cards", "", True)
CLOSED = Department(uuid4(), "قسم موقوف", "Closed", "", False)
LEVEL = uuid4()
DECLINED = ComplaintType(uuid4(), CARDS.department_id, "رفض البطاقة", "Card declined", LEVEL, True)
STOPPED = ComplaintType(uuid4(), CARDS.department_id, "نوع موقوف", "Stopped type", LEVEL, False)
IN_CLOSED_DEPARTMENT = ComplaintType(uuid4(), CLOSED.department_id, "نوع في قسم موقوف", "In a closed department", LEVEL, True)


@pytest.fixture
def selection() -> ComplaintTypeSelection:
    return ComplaintTypeSelection(
        InMemoryComplaintTypeRepository([DECLINED, STOPPED, IN_CLOSED_DEPARTMENT]),
        InMemoryDepartmentRepository([CARDS, CLOSED]),
    )


def test_only_active_types_of_active_departments_are_offered(selection) -> None:
    assert selection.list_selectable_complaint_types() == [DECLINED]
