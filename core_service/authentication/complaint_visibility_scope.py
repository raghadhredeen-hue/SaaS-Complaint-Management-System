"""Who may see which complaint: the only place for this rule (FR-17, FR-37).

Only the parties of a complaint see it, its status and its timeline:
- the customer who submitted it;
- the tenant employee the tenant admin assigned it to;
- the tenant admin, who sees every complaint of the tenant and assigns them.

An employee sees no complaint until one is assigned to them, and stops seeing
it when it is assigned to someone else. A complaint outside the scope "does not
exist" for that account (no hint that it exists). The same scope limits the
listing (in the database query) and every action on one complaint: reading it,
its status transitions, changing its status, resolving it, setting its priority.
"""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.complaint_lifecycle.complaint_domain_errors import ComplaintNotFound
from core_service.complaint_lifecycle.complaint_summary import ComplaintVisibilityFacts


@dataclass(frozen=True, slots=True)
class ComplaintVisibilityScope:
    """The default scope (no field set) is every complaint of the tenant."""

    customer_account_id: UUID | None = None  # set: only this customer's complaints
    assigned_employee_account_id: UUID | None = None  # set: only the complaints assigned to this employee

    def allows(self, complaint: ComplaintVisibilityFacts) -> bool:
        if self.customer_account_id is not None and complaint.customer_account_id != self.customer_account_id:
            return False
        if (
            self.assigned_employee_account_id is not None
            and complaint.assigned_employee_account_id != self.assigned_employee_account_id
        ):
            return False
        return True


def visibility_scope_of(account: AuthenticatedAccount) -> ComplaintVisibilityScope:
    if account.is_customer:
        return ComplaintVisibilityScope(customer_account_id=account.account_id)
    if account.is_tenant_employee:
        return ComplaintVisibilityScope(assigned_employee_account_id=account.account_id)
    return ComplaintVisibilityScope()


def ensure_account_may_view_complaint(account: AuthenticatedAccount, complaint: ComplaintVisibilityFacts) -> None:
    if not visibility_scope_of(account).allows(complaint):
        raise ComplaintNotFound(complaint.complaint_id)


class ComplaintVisibilityFactsReader(Protocol):
    def find_complaint_visibility_facts(self, complaint_id: UUID) -> ComplaintVisibilityFacts | None:
        """None when the complaint does not exist."""
        ...


class ComplaintVisibilityCheck:
    """Loads one complaint's facts and applies the rule; used before any action on that complaint."""

    def __init__(self, complaint_visibility_facts_reader: ComplaintVisibilityFactsReader) -> None:
        self._reader = complaint_visibility_facts_reader

    def ensure_account_may_view_complaint(self, account: AuthenticatedAccount, complaint_id: UUID) -> None:
        facts = self._reader.find_complaint_visibility_facts(complaint_id)
        if facts is None:
            raise ComplaintNotFound(complaint_id)
        ensure_account_may_view_complaint(account, facts)
