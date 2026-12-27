"""SQLAlchemy mapping of `complaint_text_embeddings` (migration 0021, FR-35, ADR-012), and its repository.

One row per complaint. The search orders by pgvector's cosine distance (`<=>`) against the
complaint's own embedding, among the embeddings of the same encoder and within the account's
visibility (the same SQL conditions as the complaints list). The possible duplicates are found
the same way, among the complaints of the same customer only (whoever looks at them later).
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from core_service.repositories.event_publisher_consumer.text_embedding_vector_type import TextEmbeddingVector
from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable

MAXIMUM_ENCODER_NAME_LENGTH = 200


class ComplaintTextEmbeddingRow(TenantDatabaseTable):
    __tablename__ = "complaint_text_embeddings"

    complaint_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("complaints.complaint_id", ondelete="CASCADE"), primary_key=True
    )
    embedding_encoder_name: Mapped[str] = mapped_column(String(MAXIMUM_ENCODER_NAME_LENGTH))
    complaint_text_embedding: Mapped[list[float]] = mapped_column(TextEmbeddingVector())
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
