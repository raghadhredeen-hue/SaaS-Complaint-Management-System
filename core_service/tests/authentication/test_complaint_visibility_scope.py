"""Who sees which complaint (FR-17, FR-37): only its parties. One rule for the listing and every action on one complaint."""

from uuid import uuid4

import pytest

from core_service.authentication.account_type import AccountType
from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.complaint_visibility_scope import (
    ComplaintVisibilityCheck,
    visibility_scope_of,
)
from core_service.complaint_lifecycle.complaint_domain_errors import ComplaintNotFound
from core_service.complaint_lifecycle.complaint_summary import ComplaintVisibilityFacts

CUSTOMER_ID, ASSIGNED_EMPLOYEE_ID = uuid4(), uuid4()


def _account(account_type: AccountType, account_id=None) -> AuthenticatedAccount:
    return AuthenticatedAccount(account_id or uuid4(), account_type, frozenset())


def _complaint(assigned_employee_account_id=None, customer_account_id=CUSTOMER_ID) -> ComplaintVisibilityFacts:
    return ComplaintVisibilityFacts(uuid4(), customer_account_id, assigned_employee_account_id)


@pytest.mark.parametrize(
    ("account", "complaint", "visible"),
    [
        (_account(AccountType.CUSTOMER, CUSTOMER_ID), _complaint(ASSIGNED_EMPLOYEE_ID), True),
        (_account(AccountType.CUSTOMER), _complaint(ASSIGNED_EMPLOYEE_ID), False),
        (_account(AccountType.TENANT_EMPLOYEE, ASSIGNED_EMPLOYEE_ID), _complaint(ASSIGNED_EMPLOYEE_ID), True),
        (_account(AccountType.TENANT_EMPLOYEE), _complaint(ASSIGNED_EMPLOYEE_ID), False),
        (_account(AccountType.TENANT_EMPLOYEE, ASSIGNED_EMPLOYEE_ID), _complaint(None), False),
        (_account(AccountType.TENANT_ADMIN), _complaint(ASSIGNED_EMPLOYEE_ID), True),
        (_account(AccountType.TENANT_ADMIN), _complaint(None), True),
    ],
    ids=[
        "customer_who_submitted", "another_customer", "assigned_employee", "another_employee",
        "employee_on_unassigned", "tenant_admin_on_assigned", "tenant_admin_on_unassigned",
    ],
)
def test_only_the_parties_of_a_complaint_see_it(account, complaint, visible) -> None:
    assert visibility_scope_of(account).allows(complaint) is visible


class FactsReader:
    def __init__(self, *complaints: ComplaintVisibilityFacts) -> None:
        self.by_id = {complaint.complaint_id: complaint for complaint in complaints}

    def find_complaint_visibility_facts(self, complaint_id):
        return self.by_id.get(complaint_id)


def test_a_complaint_outside_the_scope_looks_exactly_like_a_missing_one() -> None:
    assigned_to_someone_else = _complaint(uuid4())
    check = ComplaintVisibilityCheck(FactsReader(assigned_to_someone_else))
    employee = _account(AccountType.TENANT_EMPLOYEE, ASSIGNED_EMPLOYEE_ID)

    with pytest.raises(ComplaintNotFound) as outside:
        check.ensure_account_may_view_complaint(employee, assigned_to_someone_else.complaint_id)
    missing_id = uuid4()
    with pytest.raises(ComplaintNotFound) as missing:
        check.ensure_account_may_view_complaint(employee, missing_id)

    assert outside.value.details == {"complaint_id": str(assigned_to_someone_else.complaint_id)}
    assert missing.value.details == {"complaint_id": str(missing_id)}
