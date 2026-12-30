"""`ComplaintSubmission`: the customer submits a complaint (FR-10). Only the customer submits; nobody does it on their behalf.

In one transaction it:
1. stores the complaint as `new`, with department and priority awaiting the analysis;
2. records the first status transition (`null → new`, changed by the customer);
3. dispatches `ComplaintSubmitted`: the customer's confirmation and the tenant
   admins' "new complaint" emails are queued in the outbox, in this transaction (FR-22);
4. builds `ComplaintCreated` with the tenant policy snapshot and dispatches
   `ComplaintAnalysisRequested`, so it is published after the commit.

The customer may choose one of the tenant's complaint types (D17): it must be selectable
(`ComplaintTypeSelection`), it is stored on the complaint, and its priority level travels in the
snapshot, where it comes after the tenant keywords and before the urgency score.

When the tenant has published a complaint form (FR-09), the answers are checked
first against the published version, which the customer must have filled
(`ComplaintFormVersionOutdated` when the form changed meanwhile). The version and the answers
are not in the `complaints` row: `ComplaintFormAnswersSubmitted` stores them in the Document
Database after the commit (the complaint first, then its answers; see
`complaint_form_answers_storage.py`). The answers are not sent to the analysis: `ComplaintCreated`
stays the title and the description. The plan's monthly complaint limit
(D11, R3) is enforced first, under the tenant's lock: past it the complaint is refused
(`TenantMonthlyComplaintLimitReached`); the complaint that reaches it dispatches
`MonthlyComplaintLimitReached`, once a month.
"""

from collections.abc import Mapping
from uuid import UUID, uuid4

from core_service.complaint_api.complaint_api_domain_errors import ComplaintFormVersionOutdated
from core_service.complaint_lifecycle.complaint_domain_events import (
    ComplaintAnalysisRequested,
    ComplaintFormAnswersSubmitted,
    ComplaintSubmitted,
)
from core_service.complaint_lifecycle.complaint_status_transition_recording import ComplaintStatusTransitionRecorder
from core_service.complaint_lifecycle.complaint_summary import ComplaintFormAnswers, NewComplaint
from core_service.dynamic_form_engine.form_answer_validation import FormAnswer, validated_form_answers
from core_service.event_publisher_consumer.analysis_request_building import ComplaintAnalysisRequestBuilder
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
from core_service.repositories.complaint_lifecycle.complaint_record_repository_protocols import (
    ComplaintRegistrationWriter,
)
from core_service.repositories.dynamic_form_engine.complaint_form_version_repository_protocols import (
    ComplaintFormVersionReader,
)
from core_service.subscription_limits.subscription_limit_enforcement import (
    PlanLimitKind,
    SubscriptionLimitEnforcement,
)
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_setup.complaint_type import ComplaintType
from core_service.tenant_setup.complaint_type_selection import ComplaintTypeSelection
from core_service.tenant_setup.tenant_setup_domain_errors import ComplaintTypeNotSelectable


class ComplaintSubmission:
    def __init__(
        self,
        complaint_registration_writer: ComplaintRegistrationWriter,
        complaint_status_transition_recorder: ComplaintStatusTransitionRecorder,
        complaint_analysis_request_builder: ComplaintAnalysisRequestBuilder,
        domain_event_dispatcher: DomainEventDispatcher,
        *,
        subscription_limit_enforcement: SubscriptionLimitEnforcement | None = None,
        complaint_form_version_reader: ComplaintFormVersionReader | None = None,
        complaint_type_selection: ComplaintTypeSelection | None = None,
    ) -> None:
        """Without `subscription_limit_enforcement` nothing is limited, without `complaint_form_version_reader`
        there is no complaint form, and without `complaint_type_selection` no type can be chosen (the use-case
        tests that are about none of them)."""
        self._complaint_type_selection = complaint_type_selection
        self._subscription_limit_enforcement = subscription_limit_enforcement
        self._complaint_form_version_reader = complaint_form_version_reader
        self._complaint_registration_writer = complaint_registration_writer
        self._complaint_status_transition_recorder = complaint_status_transition_recorder
        self._complaint_analysis_request_builder = complaint_analysis_request_builder
        self._domain_event_dispatcher = domain_event_dispatcher

    def submit_complaint(
        self,
        tenant: ResolvedTenant,
        customer_account_id: UUID,
        complaint_title: str,
        complaint_description: str,
        form_version_id: UUID | None = None,
        form_answers: Mapping[str, object] | None = None,
        complaint_type_id: UUID | None = None,
    ) -> NewComplaint:
        filled_version_id, answers = self._checked_form_answers(form_version_id, form_answers or {})
        chosen_type = self._chosen_complaint_type(complaint_type_id)
        usage = (
            self._subscription_limit_enforcement.ensure_tenant_within_plan_limit(
                tenant.subscription_plan_limit, PlanLimitKind.MONTHLY_COMPLAINTS
            )
            if self._subscription_limit_enforcement
            else None
        )
        new_complaint = NewComplaint(
            complaint_id=uuid4(),
            reference_number=self._complaint_registration_writer.allocate_reference_number(),
            customer_account_id=customer_account_id,
            complaint_title=complaint_title.strip(),
            complaint_description=complaint_description.strip(),
            complaint_type_id=chosen_type.complaint_type_id if chosen_type else None,
        )
        self._complaint_registration_writer.add_new_complaint(new_complaint)
        if filled_version_id is not None:
            self._domain_event_dispatcher.dispatch(
                ComplaintFormAnswersSubmitted(new_complaint.complaint_id, ComplaintFormAnswers(filled_version_id, answers))
            )
        self._complaint_status_transition_recorder.record_registration(new_complaint.complaint_id, customer_account_id)
        self._domain_event_dispatcher.dispatch(
            ComplaintSubmitted(
                new_complaint.complaint_id, new_complaint.reference_number, new_complaint.complaint_title, customer_account_id
            )
        )
        self._domain_event_dispatcher.dispatch(
            ComplaintAnalysisRequested(
                self._complaint_analysis_request_builder.build_complaint_created(
                    tenant, new_complaint, chosen_type.priority_level_id if chosen_type else None
                )
            )
        )
        limit_reached = (
            self._subscription_limit_enforcement.note_complaint_accepted(usage) if self._subscription_limit_enforcement else None
        )
        if limit_reached is not None:
            self._domain_event_dispatcher.dispatch(limit_reached)
        return new_complaint

    def _chosen_complaint_type(self, complaint_type_id: UUID | None) -> ComplaintType | None:
        """D17: the type the customer chose, if any; `ComplaintTypeNotSelectable` when it cannot be chosen."""
        if complaint_type_id is None:
            return None
        if self._complaint_type_selection is None:
            raise ComplaintTypeNotSelectable(complaint_type_id)
        return self._complaint_type_selection.selectable_complaint_type(complaint_type_id)

    def _checked_form_answers(
        self, form_version_id: UUID | None, form_answers: Mapping[str, object]
    ) -> tuple[UUID | None, dict[str, FormAnswer]]:
        """The published version the customer filled, and the answers to store (FR-09)."""
        published = self._complaint_form_version_reader.find_published_complaint_form() if self._complaint_form_version_reader else None
        published_id = published.complaint_form_version_id if published else None
        filled_another_form = form_version_id != published_id
        if filled_another_form and (form_version_id is not None or (published is not None and published.fields)):
            raise ComplaintFormVersionOutdated(published_id)
        return published_id, validated_form_answers(published.fields if published else (), form_answers)
