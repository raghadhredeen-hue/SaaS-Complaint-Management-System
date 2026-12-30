"""In-memory implementation of `ComplaintTextEmbeddingRepository` (FR-35): cosine similarity over the in-memory complaints.

The SQL search (pgvector) is tested on PostgreSQL; this one serves the use-case and route tests.
"""

import math
from uuid import UUID

from core_service.event_publisher_consumer.complaint_text_embedding import ComplaintTextToEmbed, SimilarComplaint
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import (
    InMemoryComplaintRecordRepository,
    _summary_of,
)


class InMemoryComplaintTextEmbeddingRepository:
    def __init__(self, complaints: InMemoryComplaintRecordRepository) -> None:
        self._complaints = complaints
        self.embeddings: dict[UUID, tuple[str, list[float]]] = {}

    def store_complaint_text_embedding(self, complaint_id: UUID, embedding_encoder_name: str, values: list[float]) -> None:
        self.embeddings[complaint_id] = (embedding_encoder_name, list(values))

    def has_complaint_text_embedding(self, complaint_id: UUID) -> bool:
        return complaint_id in self.embeddings

    def find_similar_complaints(self, complaint_id: UUID, visibility_scope, limit: int) -> list[SimilarComplaint]:
        encoder, own = self.embeddings[complaint_id]
        found = []
        for other_id, (other_encoder, values) in self.embeddings.items():
            complaint = self._complaints.complaints[other_id]
            if other_id == complaint_id or other_encoder != encoder:
                continue
            if not visibility_scope.allows(_summary_of(complaint).visibility_facts):
                continue
            similarity = _cosine_similarity(own, values)
            found.append(SimilarComplaint(other_id, complaint.reference_number, complaint.complaint_title, complaint.status, similarity))
        return sorted(found, key=lambda item: (-item.similarity, item.reference_number))[:limit]

    def mark_possible_duplicates(self, complaint_id: UUID, minimum_similarity: float) -> None:
        this = self._complaints.complaints[complaint_id]
        encoder, own = self.embeddings[complaint_id]

        def submission(complaint):
            return complaint.submitted_at, complaint.reference_number

        similar = [
            (_cosine_similarity(own, values), self._complaints.complaints[other_id])
            for other_id, (other_encoder, values) in self.embeddings.items()
            if other_id != complaint_id and other_encoder == encoder
            and self._complaints.complaints[other_id].customer_account_id == this.customer_account_id
            and _cosine_similarity(own, values) >= minimum_similarity
        ]
        earlier = sorted(((-similarity, submission(other), other) for similarity, other in similar
                          if submission(other) < submission(this)), key=lambda item: item[:2])
        this.possible_duplicate_of_complaint_id = earlier[0][2].complaint_id if earlier else None
        for _, other in similar:
            if submission(other) > submission(this) and other.possible_duplicate_of_complaint_id is None:
                other.possible_duplicate_of_complaint_id = complaint_id

    def list_complaints_without_text_embedding(self) -> list[ComplaintTextToEmbed]:
        return [
            ComplaintTextToEmbed(complaint.complaint_id, complaint.complaint_title, complaint.complaint_description)
            for complaint in sorted(self._complaints.complaints.values(), key=lambda c: c.submitted_at)
            if complaint.complaint_id not in self.embeddings
        ]


def _cosine_similarity(first: list[float], second: list[float]) -> float:
    return sum(a * b for a, b in zip(first, second)) / (math.hypot(*first) * math.hypot(*second))
