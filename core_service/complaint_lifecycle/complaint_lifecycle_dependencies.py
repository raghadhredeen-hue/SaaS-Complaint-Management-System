"""Wiring of the complaint lifecycle (DIP): the only place that picks the SQLAlchemy implementations.

Sprint 3 (complaint submission): the registration row of a submitted complaint and the customer's timeline (FR-10,
FR-37). Status changes, resolution, assignment, comments, due dates, escalations, ratings, routing, priority and
similar complaints return with their sprints (4 to 6).
"""

from sqlalchemy.orm import Session

from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityCheck
from core_service.complaint_lifecycle.complaint_status_transition_recording import ComplaintStatusTransitionRecorder
from core_service.complaint_lifecycle.complaint_status_transition_rules import ComplaintStatusTransitionPolicy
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
from core_service.repositories.tenant_database_session import TenantDatabaseSession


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
