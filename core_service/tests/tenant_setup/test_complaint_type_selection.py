"""`ComplaintTypeSelection`: the types a customer may choose are the active types of active departments (D17)."""

from uuid import uuid4

import pytest

from core_service.tenant_setup.complaint_type import ComplaintType
from core_service.tenant_setup.complaint_type_selection import ComplaintTypeSelection
from core_service.tenant_setup.department import Department
from core_service.tenant_setup.tenant_setup_domain_errors import ComplaintTypeNotSelectable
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


def test_a_selectable_type_is_returned_with_its_level(selection) -> None:
    assert selection.selectable_complaint_type(DECLINED.complaint_type_id).priority_level_id == LEVEL


@pytest.mark.parametrize("complaint_type_id", [STOPPED.complaint_type_id, IN_CLOSED_DEPARTMENT.complaint_type_id, uuid4()])
def test_a_stopped_type_a_type_of_a_stopped_department_or_an_unknown_one_is_refused(selection, complaint_type_id) -> None:
    with pytest.raises(ComplaintTypeNotSelectable) as refused:
        selection.selectable_complaint_type(complaint_type_id)
    assert refused.value.details == {"complaint_type_id": str(complaint_type_id)}
