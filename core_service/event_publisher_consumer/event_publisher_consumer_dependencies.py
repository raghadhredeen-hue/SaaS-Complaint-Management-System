"""Wiring of the event publisher and consumer (DIP): the only place that picks their SQLAlchemy implementations.

These `*_for(session, ...)` functions serve the processes without HTTP (the AI result consumer, the
overdue recovery job, the embedding requests) and complaint submission, which publishes ComplaintCreated.
The dispatcher is the unit of work's, so the audit entries of a change are written in the same
transaction as the change.
"""

from sqlalchemy.orm import Session

from message_broker import IntegrationEventPublisher

from core_service.complaint_lifecycle.complaint_lifecycle_dependencies import (
    complaint_department_routing_for,
    complaint_priority_assignment_for,
)
from core_service.event_publisher_consumer.ai_analysis_result_application import AiAnalysisResultApplication
from core_service.event_publisher_consumer.analysis_request_building import ComplaintAnalysisRequestBuilder
from core_service.event_publisher_consumer.complaint_text_embedding_storage import (
    ComplaintTextEmbeddingStorage,
    MissingComplaintTextEmbeddingRequests,
)
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
from core_service.event_publisher_consumer.overdue_analysis_recovery import OverdueAnalysisRecovery
from core_service.repositories.complaint_lifecycle.complaint_record_repository import (
    SqlAlchemyComplaintRecordRepository,
)
from core_service.repositories.event_publisher_consumer.complaint_text_embedding_tables import (
    SqlAlchemyComplaintTextEmbeddingRepository,
)
from core_service.repositories.tenant_setup.ai_analysis_settings_repository import (
    SqlAlchemyAiAnalysisSettingsRepository,
)
from core_service.repositories.tenant_setup.department_repository import SqlAlchemyDepartmentRepository
from core_service.repositories.tenant_setup.priority_level_repository import SqlAlchemyPriorityLevelRepository


def ai_analysis_result_application_for(
    tenant_database_session: Session, domain_event_dispatcher: DomainEventDispatcher
) -> AiAnalysisResultApplication:
    return AiAnalysisResultApplication(
        complaint_department_routing_for(tenant_database_session, domain_event_dispatcher),
        complaint_priority_assignment_for(tenant_database_session, domain_event_dispatcher),
        complaint_text_embedding_storage_for(tenant_database_session),
        complaint_extracted_details_writer=SqlAlchemyComplaintRecordRepository(tenant_database_session),
    )


def complaint_text_embedding_storage_for(tenant_database_session: Session) -> ComplaintTextEmbeddingStorage:
    """Also used by the result consumer for the embeddings computed on request (FR-35)."""
    return ComplaintTextEmbeddingStorage(SqlAlchemyComplaintTextEmbeddingRepository(tenant_database_session))


def missing_complaint_text_embedding_requests_for(
    tenant_database_session: Session, integration_event_publisher: IntegrationEventPublisher
) -> MissingComplaintTextEmbeddingRequests:
    return MissingComplaintTextEmbeddingRequests(
        SqlAlchemyComplaintTextEmbeddingRepository(tenant_database_session), integration_event_publisher
    )


def overdue_analysis_recovery_for(
    tenant_database_session: Session, domain_event_dispatcher: DomainEventDispatcher
) -> OverdueAnalysisRecovery:
    return OverdueAnalysisRecovery(
        SqlAlchemyComplaintRecordRepository(tenant_database_session),
        complaint_department_routing_for(tenant_database_session, domain_event_dispatcher),
        complaint_priority_assignment_for(tenant_database_session, domain_event_dispatcher),
    )


def complaint_analysis_request_builder_for(tenant_database_session: Session) -> ComplaintAnalysisRequestBuilder:
    return ComplaintAnalysisRequestBuilder(
        department_reader=SqlAlchemyDepartmentRepository(tenant_database_session),
        priority_level_reader=SqlAlchemyPriorityLevelRepository(tenant_database_session),
        ai_analysis_settings_reader=SqlAlchemyAiAnalysisSettingsRepository(tenant_database_session),
    )
