"""Keeping the text embeddings of the complaints (FR-35, ADR-012).

- `ComplaintTextEmbeddingStorage` stores the embedding the AI Microservice sent, with an
  analysis result or computed on request; a result without one stores nothing, and neither
  does an all-zero embedding (a text with no word to compare has no direction, so no distance).
  Each stored embedding then marks the possible duplicates: the complaint itself, against the
  same customer's earlier complaints, and those later complaints of the customer that have no
  mark yet, against it (an earlier complaint's embedding may arrive after a later one's).
- `MissingComplaintTextEmbeddingRequests` asks the AI Microservice for the embedding of each
  complaint of a tenant that has none (those submitted before embeddings existed): only the
  embedding comes back, the department and the priority are not touched.
"""

from typing import Protocol
from uuid import UUID

from message_broker import ComplaintTextEmbeddingRequested, IntegrationEventPublisher

from core_service.event_publisher_consumer.complaint_text_embedding import (
    POSSIBLE_DUPLICATE_MINIMUM_SIMILARITY,
    ComplaintTextToEmbed,
    SimilarComplaint,
)
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant


class ComplaintTextEmbeddingRepository(Protocol):
    def store_complaint_text_embedding(self, complaint_id: UUID, embedding_encoder_name: str, values: list[float]) -> None: ...

    def has_complaint_text_embedding(self, complaint_id: UUID) -> bool: ...

    def find_similar_complaints(self, complaint_id: UUID, visibility_scope, limit: int) -> list[SimilarComplaint]:
        """Nearest first, within the `ComplaintVisibilityScope`, among embeddings of the same encoder."""
        ...

    def list_complaints_without_text_embedding(self) -> list[ComplaintTextToEmbed]: ...

    def mark_possible_duplicates(self, complaint_id: UUID, minimum_similarity: float) -> None:
        """Among the same customer's complaints with an embedding of the same encoder: the complaint gets the most
        similar earlier one reaching `minimum_similarity` (or no mark), and each later one without a mark that
        reaches it gets this complaint."""
        ...


class ComplaintTextEmbeddingStorage:
    def __init__(self, complaint_text_embedding_repository: ComplaintTextEmbeddingRepository) -> None:
        self._repository = complaint_text_embedding_repository

    def store_complaint_text_embedding(
        self, complaint_id: UUID, embedding_encoder_name: str | None, values: list[float] | None
    ) -> None:
        if values and embedding_encoder_name and any(values):
            self._repository.store_complaint_text_embedding(complaint_id, embedding_encoder_name, values)
            self._repository.mark_possible_duplicates(complaint_id, POSSIBLE_DUPLICATE_MINIMUM_SIMILARITY)


class MissingComplaintTextEmbeddingRequests:
    def __init__(
        self,
        complaint_text_embedding_repository: ComplaintTextEmbeddingRepository,
        integration_event_publisher: IntegrationEventPublisher,
    ) -> None:
        self._repository = complaint_text_embedding_repository
        self._publisher = integration_event_publisher

    def request_missing_embeddings(self, tenant: ResolvedTenant) -> int:
        """The number of embeddings requested."""
        missing = self._repository.list_complaints_without_text_embedding()
        for complaint in missing:
            self._publisher.publish_integration_event(ComplaintTextEmbeddingRequested(
                tenant_id=tenant.tenant_id, complaint_id=complaint.complaint_id,
                complaint_title=complaint.complaint_title, complaint_description=complaint.complaint_description,
            ))
        return len(missing)
