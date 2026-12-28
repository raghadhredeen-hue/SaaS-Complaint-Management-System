"""FR-09: the complaint first, then its answers. The answers go to the Document Database after the complaint's
transaction commits; when that write fails the complaint stays saved, without its answers (the owner's decision).

Sprint 4 (automatic analysis): the status transition recorder takes no complaint status writer until the status
changes return (Sprint 5).
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from core_service.complaint_api.complaint_submission import ComplaintSubmission
from core_service.complaint_lifecycle.complaint_status_transition_recording import ComplaintStatusTransitionRecorder
from core_service.complaint_lifecycle.complaint_status_transition_rules import ComplaintStatusTransitionPolicy
from core_service.complaint_lifecycle.complaint_summary import ComplaintFormAnswers
from core_service.dynamic_form_engine.complaint_form_answers_storage import subscribe_complaint_form_answers_storage
from core_service.dynamic_form_engine.complaint_form_publishing import (
    ComplaintFormFieldChanges,
    ComplaintFormPublishing,
)
from core_service.dynamic_form_engine.complaint_form_version import ComplaintFormFieldType
from core_service.event_publisher_consumer.analysis_request_building import ComplaintAnalysisRequestBuilder
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tests.in_memory_repositories.in_memory_account_and_settings_readers import InMemoryAiAnalysisSettingsRepository
from core_service.tests.in_memory_repositories.in_memory_complaint_form_answers_repository import (
    InMemoryComplaintFormAnswersRepository,
)
from core_service.tests.in_memory_repositories.in_memory_complaint_form_version_repository import (
    InMemoryComplaintFormVersionRepository,
)
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import InMemoryComplaintRecordRepository
from core_service.tests.in_memory_repositories.in_memory_complaint_status_transition_repository import (
    InMemoryComplaintStatusTransitionRepository,
)
from core_service.tests.in_memory_repositories.in_memory_department_repository import InMemoryDepartmentRepository
from core_service.tests.in_memory_repositories.in_memory_priority_level_repository import InMemoryPriorityLevelRepository

TENANT = ResolvedTenant(uuid4(), "north-telecom", "tenant_north_telecom", "North Telecom")


class FailingAnswersWriter:
    def add_complaint_form_answers(self, complaint_id, answers) -> None:
        raise ConnectionError("the Document Database is unreachable")


class Setting:
    def __init__(self, priority_levels, answers_writer) -> None:
        self.complaints = InMemoryComplaintRecordRepository()
        self.forms = InMemoryComplaintFormVersionRepository()
        subscriptions = DomainEventSubscriptions()
        subscribe_complaint_form_answers_storage(subscriptions, answers_writer)
        self.dispatcher = DomainEventDispatcher(subscriptions)
        self.submission = ComplaintSubmission(
            self.complaints,
            ComplaintStatusTransitionRecorder(
                InMemoryComplaintStatusTransitionRepository(), ComplaintStatusTransitionPolicy(),
                self.dispatcher, lambda: datetime.now(UTC),
            ),
            ComplaintAnalysisRequestBuilder(
                InMemoryDepartmentRepository([]), InMemoryPriorityLevelRepository(priority_levels),
                InMemoryAiAnalysisSettingsRepository(),
            ),
            self.dispatcher,
            complaint_form_version_reader=self.forms,
        )

    def publish(self, *labels):
        changes = [ComplaintFormFieldChanges(None, ComplaintFormFieldType.TEXT, label, label, False) for label in labels]
        return ComplaintFormPublishing(self.forms, self.forms).publish_complaint_form(changes, uuid4())


def test_the_answers_are_stored_after_the_complaint_s_transaction_commits(seeded_priority_levels) -> None:
    answers = InMemoryComplaintFormAnswersRepository()
    setting = Setting(seeded_priority_levels, answers)
    form = setting.publish("رقم الحساب")
    key = form.fields[0].key

    new_complaint = setting.submission.submit_complaint(
        TENANT, uuid4(), "عنوان", "وصف", form.complaint_form_version_id, {key: "77-1234"}
    )

    assert answers.answers == {}  # nothing in the Document Database before the commit
    setting.dispatcher.run_after_commit_subscribers()
    assert answers.answers == {
        new_complaint.complaint_id: ComplaintFormAnswers(form.complaint_form_version_id, {key: "77-1234"})
    }


def test_a_complaint_without_a_form_stores_no_answers(seeded_priority_levels) -> None:
    answers = InMemoryComplaintFormAnswersRepository()
    setting = Setting(seeded_priority_levels, answers)

    setting.submission.submit_complaint(TENANT, uuid4(), "عنوان", "وصف")
    setting.dispatcher.run_after_commit_subscribers()

    assert answers.answers == {}


def test_the_complaint_stays_saved_when_its_answers_cannot_be_stored(seeded_priority_levels, caplog) -> None:
    setting = Setting(seeded_priority_levels, FailingAnswersWriter())
    form = setting.publish("رقم الحساب")

    new_complaint = setting.submission.submit_complaint(
        TENANT, uuid4(), "عنوان", "وصف", form.complaint_form_version_id, {form.fields[0].key: "77-1234"}
    )
    setting.dispatcher.run_after_commit_subscribers()

    assert new_complaint.complaint_id in setting.complaints.complaints
    assert "ComplaintFormAnswersSubmitted" in caplog.text


@pytest.fixture(autouse=True)
def _log_errors(caplog):
    caplog.set_level("ERROR")
