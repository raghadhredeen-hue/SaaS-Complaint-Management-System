"""Wiring of the complaint lifecycle (DIP): the only place that picks the SQLAlchemy implementations.

Sprint 4 (automatic analysis): the registration row of a submitted complaint and the customer's timeline (FR-10,
FR-37), department routing and priority assignment, automatic and manual (FR-12 to FR-14), and similar complaints
(FR-35). Status changes, resolution, assignment, comments, due dates, escalations and ratings return with Sprints 5
and 6.
"""

from fastapi import Depends
from sqlalchemy.orm import Session

from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityCheck
from core_service.complaint_lifecycle.complaint_department_routing import ComplaintDepartmentRouting
from core_service.complaint_lifecycle.complaint_priority_assignment import ComplaintPriorityAssignment
from core_service.complaint_lifecycle.complaint_status_transition_recording import ComplaintStatusTransitionRecorder
from core_service.complaint_lifecycle.complaint_status_transition_rules import ComplaintStatusTransitionPolicy
from core_service.complaint_lifecycle.similar_complaint_lookup import SimilarComplaintLookup
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
from core_service.repositories.complaint_lifecycle.complaint_record_repository import (
    SqlAlchemyComplaintRecordRepository,
)
from core_service.repositories.complaint_lifecycle.complaint_status_transition_listing_query import (
    ComplaintStatusTransitionListingQuery,
)
from core_service.repositories.complaint_lifecycle.complaint_status_transition_repository import (
    SqlAlchemyComplaintStatusTransitionRepository,
)
from core_service.repositories.event_publisher_consumer.complaint_text_embedding_tables import (
    SqlAlchemyComplaintTextEmbeddingRepository,
)
from core_service.repositories.tenant_database_session import TenantDatabaseSession, get_domain_event_dispatcher
from core_service.repositories.tenant_setup.department_repository import SqlAlchemyDepartmentRepository
from core_service.repositories.tenant_setup.priority_level_repository import SqlAlchemyPriorityLevelRepository


def complaint_status_transition_recorder_for(
    tenant_database_session: Session, domain_event_dispatcher: DomainEventDispatcher
) -> ComplaintStatusTransitionRecorder:
    """Also used by complaint submission (FR-10) to record the registration row."""
    return ComplaintStatusTransitionRecorder(
        complaint_status_transition_appender=SqlAlchemyComplaintStatusTransitionRepository(tenant_database_session),
        complaint_status_transition_policy=ComplaintStatusTransitionPolicy(),
        domain_event_dispatcher=domain_event_dispatcher,
    )


def get_complaint_status_transition_listing_query(
    tenant_database_session: TenantDatabaseSession,
) -> ComplaintStatusTransitionListingQuery:
    return ComplaintStatusTransitionListingQuery(
        complaint_visibility_check=ComplaintVisibilityCheck(SqlAlchemyComplaintRecordRepository(tenant_database_session)),
        complaint_status_transition_reader=SqlAlchemyComplaintStatusTransitionRepository(
            tenant_database_session
        ),
    )


def complaint_priority_assignment_for(
    tenant_database_session: Session, domain_event_dispatcher: DomainEventDispatcher
) -> ComplaintPriorityAssignment:
    """Also used by the AI result consumer and the overdue recovery job (`event_publisher_consumer`)."""
    return ComplaintPriorityAssignment(
        complaint_priority_assignment_writer=SqlAlchemyComplaintRecordRepository(tenant_database_session),
        priority_level_reader=SqlAlchemyPriorityLevelRepository(tenant_database_session),
        domain_event_dispatcher=domain_event_dispatcher,
    )


def complaint_department_routing_for(
    tenant_database_session: Session, domain_event_dispatcher: DomainEventDispatcher
) -> ComplaintDepartmentRouting:
    """Also used by the AI result consumer and the overdue recovery job (`event_publisher_consumer`)."""
    return ComplaintDepartmentRouting(
        complaint_department_routing_writer=SqlAlchemyComplaintRecordRepository(tenant_database_session),
        department_reader=SqlAlchemyDepartmentRepository(tenant_database_session),
        domain_event_dispatcher=domain_event_dispatcher,
    )


def get_complaint_department_routing(
    tenant_database_session: TenantDatabaseSession,
    domain_event_dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
) -> ComplaintDepartmentRouting:
    return complaint_department_routing_for(tenant_database_session, domain_event_dispatcher)


def get_complaint_priority_assignment(
    tenant_database_session: TenantDatabaseSession,
    domain_event_dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
) -> ComplaintPriorityAssignment:
    return complaint_priority_assignment_for(tenant_database_session, domain_event_dispatcher)


def get_similar_complaint_lookup(tenant_database_session: TenantDatabaseSession) -> SimilarComplaintLookup:
    return SimilarComplaintLookup(SqlAlchemyComplaintTextEmbeddingRepository(tenant_database_session))
