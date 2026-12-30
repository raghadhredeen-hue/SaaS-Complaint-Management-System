"""FR-39: the assigned employee escalates a complaint to the tenant admins; a record only, the status stays."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from core_service.complaint_lifecycle.complaint_domain_errors import (
    ComplaintClosedForEscalation,
    ComplaintEscalationNotAllowed,
)
from core_service.complaint_lifecycle.complaint_domain_events import ComplaintEscalatedToTenantAdmin
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.complaint_lifecycle.complaint_escalation import ComplaintEscalationRecorder
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import InMemoryComplaintRecordRepository
from core_service.tests.in_memory_repositories.in_memory_internal_comment_and_escalation_repositories import (
    InMemoryComplaintEscalationRepository,
)

ESCALATED_AT = datetime(2026, 11, 25, 10, 0, tzinfo=UTC)
EMPLOYEE_ID = uuid4()


class Setting:
    def __init__(self, status: ComplaintStatus = ComplaintStatus.IN_PROGRESS) -> None:
        self.complaints = InMemoryComplaintRecordRepository()
        self.escalations = InMemoryComplaintEscalationRepository(self.complaints)
        self.events: list[ComplaintEscalatedToTenantAdmin] = []
        subscriptions = DomainEventSubscriptions()
        subscriptions.subscribe_in_transaction(ComplaintEscalatedToTenantAdmin, self.events.append)
        self.recorder = ComplaintEscalationRecorder(
            self.escalations, DomainEventDispatcher(subscriptions), lambda: ESCALATED_AT
        )
        self.complaint = self.complaints.add_complaint(status=status, assigned_employee_account_id=EMPLOYEE_ID)


@pytest.mark.parametrize("status", [ComplaintStatus.NEW, ComplaintStatus.IN_PROGRESS, ComplaintStatus.RESOLVED])
def test_the_assigned_employee_escalates_an_open_complaint_and_its_status_does_not_change(status) -> None:
    setting = Setting(status)

    escalation = setting.recorder.escalate_to_tenant_admin(setting.complaint.complaint_id, EMPLOYEE_ID, "يحتاج موافقة")

    assert setting.recorder.list_complaint_escalations(setting.complaint.complaint_id) == [escalation]
    assert (escalation.escalated_by_account_id, escalation.escalation_reason, escalation.escalated_at) == (
        EMPLOYEE_ID, "يحتاج موافقة", ESCALATED_AT,
    )
    assert setting.complaint.status is status
    assert setting.complaints.row_lock_count == 1
    assert setting.events == [ComplaintEscalatedToTenantAdmin(
        setting.complaint.complaint_id, escalation.complaint_escalation_id, EMPLOYEE_ID, "يحتاج موافقة"
    )]


def test_the_same_complaint_can_be_escalated_again() -> None:
    setting = Setting()

    setting.recorder.escalate_to_tenant_admin(setting.complaint.complaint_id, EMPLOYEE_ID, "أول")
    setting.recorder.escalate_to_tenant_admin(setting.complaint.complaint_id, EMPLOYEE_ID, "ثان")

    assert [item.escalation_reason for item in setting.recorder.list_complaint_escalations(setting.complaint.complaint_id)] == [
        "أول", "ثان",
    ]


def test_only_the_assigned_employee_escalates() -> None:
    setting = Setting()

    with pytest.raises(ComplaintEscalationNotAllowed):
        setting.recorder.escalate_to_tenant_admin(setting.complaint.complaint_id, uuid4(), "لست المسند إليه")

    assert setting.escalations.escalations == [] and setting.events == []


def test_a_closed_complaint_is_not_escalated() -> None:
    setting = Setting(ComplaintStatus.CLOSED)

    with pytest.raises(ComplaintClosedForEscalation):
        setting.recorder.escalate_to_tenant_admin(setting.complaint.complaint_id, EMPLOYEE_ID, "متأخر")

    assert setting.escalations.escalations == [] and setting.events == []
