"""Wiring of the complaint lifecycle (DIP): the only place that picks the SQLAlchemy implementations."""

from fastapi import Depends
from sqlalchemy.orm import Session

from core_service.authentication.authentication_dependencies import active_tenant_employee_check_for
from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityCheck
from core_service.complaint_lifecycle.complaint_assignment import ComplaintAssignment
from core_service.complaint_lifecycle.complaint_department_routing import ComplaintDepartmentRouting
from core_service.complaint_lifecycle.complaint_due_date_management import ComplaintDueDateManagement
from core_service.complaint_lifecycle.complaint_escalation import ComplaintEscalationRecorder
from core_service.complaint_lifecycle.complaint_priority_assignment import ComplaintPriorityAssignment
from core_service.complaint_lifecycle.complaint_resolution import ComplaintResolution
from core_service.complaint_lifecycle.complaint_status_transition_recording import ComplaintStatusTransitionRecorder
from core_service.complaint_lifecycle.complaint_status_transition_rules import ComplaintStatusTransitionPolicy
from core_service.complaint_lifecycle.internal_comment_posting import InternalCommentPosting
from core_service.complaint_lifecycle.similar_complaint_lookup import SimilarComplaintLookup
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
from core_service.repositories.complaint_lifecycle.complaint_escalation_tables import (
    SqlAlchemyComplaintEscalationRepository,
)
from core_service.repositories.complaint_lifecycle.complaint_record_repository import (
    SqlAlchemyComplaintRecordRepository,
)
from core_service.repositories.complaint_lifecycle.complaint_status_transition_listing_query import (
    ComplaintStatusTransitionListingQuery,
)
from core_service.repositories.complaint_lifecycle.complaint_status_transition_repository import (
    SqlAlchemyComplaintStatusTransitionRepository,
)
from core_service.repositories.complaint_lifecycle.internal_comment_repository import (
    SqlAlchemyInternalCommentRepository,
)
from core_service.repositories.event_publisher_consumer.complaint_text_embedding_tables import (
    SqlAlchemyComplaintTextEmbeddingRepository,
)
from core_service.repositories.tenant_database_session import TenantDatabaseSession, get_domain_event_dispatcher
from core_service.repositories.tenant_setup.department_repository import SqlAlchemyDepartmentRepository
from core_service.repositories.tenant_setup.priority_level_repository import SqlAlchemyPriorityLevelRepository
from core_service.repositories.tenant_setup.tenant_profile_repository import SqlAlchemyTenantProfileRepository


def complaint_status_transition_recorder_for(
    tenant_database_session: Session, domain_event_dispatcher: DomainEventDispatcher
) -> ComplaintStatusTransitionRecorder:
    """Also used by complaint submission (FR-10) to record the registration row."""
    return ComplaintStatusTransitionRecorder(
        complaint_current_status_writer=SqlAlchemyComplaintRecordRepository(tenant_database_session),
        complaint_status_transition_appender=SqlAlchemyComplaintStatusTransitionRepository(tenant_database_session),
        complaint_status_transition_policy=ComplaintStatusTransitionPolicy(),
        domain_event_dispatcher=domain_event_dispatcher,
    )


def get_complaint_status_transition_recorder(
    tenant_database_session: TenantDatabaseSession,
    domain_event_dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
) -> ComplaintStatusTransitionRecorder:
    return complaint_status_transition_recorder_for(tenant_database_session, domain_event_dispatcher)


def get_complaint_resolution(
    tenant_database_session: TenantDatabaseSession,
    complaint_status_transition_recorder: ComplaintStatusTransitionRecorder = Depends(
        get_complaint_status_transition_recorder
    ),
) -> ComplaintResolution:
    return ComplaintResolution(
        complaint_resolution_summary_writer=SqlAlchemyComplaintRecordRepository(tenant_database_session),
        complaint_status_transition_recorder=complaint_status_transition_recorder,
    )


def get_complaint_assignment(
    tenant_database_session: TenantDatabaseSession,
    domain_event_dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
) -> ComplaintAssignment:
    return ComplaintAssignment(
        SqlAlchemyComplaintRecordRepository(tenant_database_session),
        active_tenant_employee_check_for(tenant_database_session),
        domain_event_dispatcher,
    )


def get_complaint_status_transition_listing_query(
    tenant_database_session: TenantDatabaseSession,
) -> ComplaintStatusTransitionListingQuery:
    return ComplaintStatusTransitionListingQuery(
        complaint_visibility_check=ComplaintVisibilityCheck(SqlAlchemyComplaintRecordRepository(tenant_database_session)),
        complaint_status_transition_reader=SqlAlchemyComplaintStatusTransitionRepository(
            tenant_database_session
        ),
        account_display_name_reader=SqlAlchemyUserAccountRepository(tenant_database_session),
    )


def get_internal_comment_posting(
    tenant_database_session: TenantDatabaseSession,
    domain_event_dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
) -> InternalCommentPosting:
    comments = SqlAlchemyInternalCommentRepository(tenant_database_session)
    return InternalCommentPosting(comments, comments, domain_event_dispatcher)


def get_complaint_due_date_management(
    tenant_database_session: TenantDatabaseSession,
    domain_event_dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
) -> ComplaintDueDateManagement:
    return ComplaintDueDateManagement(
        SqlAlchemyComplaintRecordRepository(tenant_database_session),
        SqlAlchemyPriorityLevelRepository(tenant_database_session),
        lambda: SqlAlchemyTenantProfileRepository(tenant_database_session).get_tenant_profile().profile.time_zone,
        domain_event_dispatcher,
    )


def get_complaint_escalation_recorder(
    tenant_database_session: TenantDatabaseSession,
    domain_event_dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
) -> ComplaintEscalationRecorder:
    return ComplaintEscalationRecorder(SqlAlchemyComplaintEscalationRepository(tenant_database_session), domain_event_dispatcher)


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
