"""`SimilarComplaintLookup`: the complaints nearest to one complaint, for the staff (FR-35, ADR-012).

The route has already checked that the account is staff and sees the complaint. The list
keeps the visibility rule (ADR-018): the tenant admin gets the nearest of the whole tenant,
an employee the nearest of the complaints assigned to them. A complaint whose embedding has
not arrived yet has no list, and says so.
"""

from dataclasses import dataclass
from uuid import UUID

from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.complaint_visibility_scope import visibility_scope_of
from core_service.event_publisher_consumer.complaint_text_embedding import MAXIMUM_SIMILAR_COMPLAINTS, SimilarComplaint
from core_service.event_publisher_consumer.complaint_text_embedding_storage import ComplaintTextEmbeddingRepository


@dataclass(frozen=True, slots=True)
class SimilarComplaintsAnswer:
    is_embedding_available: bool
    similar_complaints: list[SimilarComplaint]


class SimilarComplaintLookup:
    def __init__(self, complaint_text_embedding_repository: ComplaintTextEmbeddingRepository) -> None:
        self._repository = complaint_text_embedding_repository

    def similar_complaints_for(self, account: AuthenticatedAccount, complaint_id: UUID) -> SimilarComplaintsAnswer:
        if not self._repository.has_complaint_text_embedding(complaint_id):
            return SimilarComplaintsAnswer(False, [])
        return SimilarComplaintsAnswer(True, self._repository.find_similar_complaints(
            complaint_id, visibility_scope_of(account), MAXIMUM_SIMILAR_COMPLAINTS
        ))
