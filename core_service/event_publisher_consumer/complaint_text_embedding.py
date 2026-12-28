"""Text embeddings and similar complaints (FR-35, ADR-012), independent of any database.

The AI Microservice computes the embedding of a complaint's title and description; Core
Service keeps it in the tenant's own database and finds there the nearest complaints by
cosine distance, among the complaints the account may see. Embeddings of different encoders
are never compared (`embedding_encoder_name`).

The same embeddings mark a complaint as the possible duplicate of an earlier complaint of the
same customer when their similarity reaches `POSSIBLE_DUPLICATE_MINIMUM_SIMILARITY`: the staff
see the mark and the earlier complaint, and nothing clears it.
"""

from dataclasses import dataclass
from uuid import UUID

from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus

MAXIMUM_SIMILAR_COMPLAINTS = 3
POSSIBLE_DUPLICATE_MINIMUM_SIMILARITY = 0.90


@dataclass(frozen=True, slots=True)
class SimilarComplaint:
    complaint_id: UUID
    reference_number: str
    complaint_title: str
    status: ComplaintStatus
    similarity: float  # cosine similarity of the two embeddings: 1 is the same words


@dataclass(frozen=True, slots=True)
class ComplaintTextToEmbed:
    """A complaint without an embedding, as its embedding is requested."""

    complaint_id: UUID
    complaint_title: str
    complaint_description: str
