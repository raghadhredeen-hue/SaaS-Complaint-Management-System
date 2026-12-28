"""Wiring of complaint intake (DIP): the complaint form (FR-09), submission (FR-10) and attachments (FR-30)."""

from fastapi import Depends

import core_service.repositories.subscription_limits.plan_usage_tables  # noqa: F401  (maps the D11 notices table)

from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityCheck
from core_service.complaint_api.complaint_attachment_management import ComplaintAttachmentManagement
from core_service.complaint_api.complaint_submission import ComplaintSubmission
from core_service.complaint_lifecycle.complaint_lifecycle_dependencies import complaint_status_transition_recorder_for
from core_service.dynamic_form_engine.complaint_form_answer_reading import ComplaintFormAnswerReading
from core_service.dynamic_form_engine.complaint_form_publishing import ComplaintFormPublishing
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
from core_service.event_publisher_consumer.event_publisher_consumer_dependencies import (
    complaint_analysis_request_builder_for,
)
from core_service.repositories.complaint_api.complaint_attachment_repository import (
    SqlAlchemyComplaintAttachmentRepository,
)
from core_service.repositories.complaint_lifecycle.complaint_record_repository import (
    SqlAlchemyComplaintRecordRepository,
)
from core_service.repositories.dynamic_form_engine.complaint_form_answers_repository import (
    DocumentComplaintFormAnswersRepository,
)
from core_service.repositories.dynamic_form_engine.complaint_form_version_repository import (
    DocumentComplaintFormVersionRepository,
    postgresql_publishing_lock,
)
from core_service.repositories.dynamic_form_engine.tenant_document_collections import (
    TenantDocumentCollections,
    get_tenant_document_collections,
)
from core_service.repositories.tenant_database_session import TenantDatabaseSession, get_domain_event_dispatcher
from core_service.subscription_limits.subscription_limit_enforcement import subscription_limit_enforcement_for
from core_service.tenant_file_storage.tenant_file_storage_dependencies import get_tenant_file_storage
from core_service.tenant_file_storage.tenant_file_storage_protocol import TenantFileStorage
from core_service.tenant_setup.tenant_setup_dependencies import get_complaint_type_selection


def complaint_form_versions_for(
    tenant_database_session: TenantDatabaseSession,
    collections: TenantDocumentCollections = Depends(get_tenant_document_collections),
) -> DocumentComplaintFormVersionRepository:
    """The tenant's form versions in the Document Database; publishing is serialized in the tenant's PostgreSQL transaction."""
    return DocumentComplaintFormVersionRepository(collections, postgresql_publishing_lock(tenant_database_session))


def get_complaint_submission(
    tenant_database_session: TenantDatabaseSession,
    domain_event_dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
    form_versions: DocumentComplaintFormVersionRepository = Depends(complaint_form_versions_for),
) -> ComplaintSubmission:
    return ComplaintSubmission(
        complaint_registration_writer=SqlAlchemyComplaintRecordRepository(tenant_database_session),
        complaint_status_transition_recorder=complaint_status_transition_recorder_for(
            tenant_database_session, domain_event_dispatcher
        ),
        complaint_analysis_request_builder=complaint_analysis_request_builder_for(tenant_database_session),
        domain_event_dispatcher=domain_event_dispatcher,
        subscription_limit_enforcement=subscription_limit_enforcement_for(tenant_database_session),
        complaint_form_version_reader=form_versions,
        complaint_type_selection=get_complaint_type_selection(tenant_database_session),
    )


def get_complaint_form_publishing(
    form_versions: DocumentComplaintFormVersionRepository = Depends(complaint_form_versions_for),
) -> ComplaintFormPublishing:
    return ComplaintFormPublishing(form_versions, form_versions)


def get_complaint_form_answer_reading(
    form_versions: DocumentComplaintFormVersionRepository = Depends(complaint_form_versions_for),
    collections: TenantDocumentCollections = Depends(get_tenant_document_collections),
) -> ComplaintFormAnswerReading:
    return ComplaintFormAnswerReading(DocumentComplaintFormAnswersRepository(collections), form_versions)



def get_complaint_attachment_management(
    tenant_database_session: TenantDatabaseSession,
    domain_event_dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
    tenant_file_storage: TenantFileStorage = Depends(get_tenant_file_storage),
) -> ComplaintAttachmentManagement:
    attachments = SqlAlchemyComplaintAttachmentRepository(tenant_database_session)
    return ComplaintAttachmentManagement(
        ComplaintVisibilityCheck(SqlAlchemyComplaintRecordRepository(tenant_database_session)),
        attachments,
        attachments,
        tenant_file_storage,
        domain_event_dispatcher,
    )
