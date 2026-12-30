"""SQLAlchemy mapping of `complaint_text_embeddings` (migration 0021, FR-35, ADR-012), and its repository.

One row per complaint. The search orders by pgvector's cosine distance (`<=>`) against the
complaint's own embedding, among the embeddings of the same encoder and within the account's
visibility (the same SQL conditions as the complaints list). The possible duplicates are found
the same way, among the complaints of the same customer only (whoever looks at them later).
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Float, ForeignKey, String, Uuid, and_, func, select, tuple_, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Mapped, Session, aliased, mapped_column

from core_service.event_publisher_consumer.complaint_text_embedding import ComplaintTextToEmbed, SimilarComplaint
from core_service.repositories.complaint_lifecycle.complaint_record_repository import complaint_visibility_conditions
from core_service.repositories.complaint_lifecycle.complaint_tables import ComplaintRow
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


class SqlAlchemyComplaintTextEmbeddingRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def store_complaint_text_embedding(self, complaint_id: UUID, embedding_encoder_name: str, values: list[float]) -> None:
        """Inserts or replaces: a re-delivered result or a newer encoder leaves one row."""
        statement = insert(ComplaintTextEmbeddingRow).values(
            complaint_id=complaint_id, embedding_encoder_name=embedding_encoder_name, complaint_text_embedding=values
        )
        self._session.execute(statement.on_conflict_do_update(
            index_elements=[ComplaintTextEmbeddingRow.complaint_id],
            set_={
                "embedding_encoder_name": statement.excluded.embedding_encoder_name,
                "complaint_text_embedding": statement.excluded.complaint_text_embedding,
                "computed_at": func.now(),
            },
        ))

    def has_complaint_text_embedding(self, complaint_id: UUID) -> bool:
        return self._session.get(ComplaintTextEmbeddingRow, complaint_id) is not None

    def find_similar_complaints(self, complaint_id: UUID, visibility_scope, limit: int) -> list[SimilarComplaint]:
        own = aliased(ComplaintTextEmbeddingRow)
        other = aliased(ComplaintTextEmbeddingRow)
        distance = other.complaint_text_embedding.op("<=>", return_type=Float)(own.complaint_text_embedding)
        rows = self._session.execute(
            select(
                ComplaintRow.complaint_id, ComplaintRow.reference_number, ComplaintRow.complaint_title,
                ComplaintRow.status, (1 - distance).label("similarity"),
            )
            .join(other, other.complaint_id == ComplaintRow.complaint_id)
            .join(own, and_(own.complaint_id == complaint_id, own.embedding_encoder_name == other.embedding_encoder_name))
            .where(ComplaintRow.complaint_id != complaint_id, *complaint_visibility_conditions(visibility_scope))
            .order_by(distance, ComplaintRow.reference_number)
            .limit(limit)
        ).all()
        return [SimilarComplaint(row.complaint_id, row.reference_number, row.complaint_title, row.status, float(row.similarity))
                for row in rows]

    def mark_possible_duplicates(self, complaint_id: UUID, minimum_similarity: float) -> None:
        this = self._session.execute(
            select(ComplaintRow.customer_account_id, ComplaintRow.submitted_at, ComplaintRow.reference_number)
            .where(ComplaintRow.complaint_id == complaint_id)
        ).one()
        own = aliased(ComplaintTextEmbeddingRow)
        other = aliased(ComplaintTextEmbeddingRow)
        distance = other.complaint_text_embedding.op("<=>", return_type=Float)(own.complaint_text_embedding)
        order_of_submission = tuple_(ComplaintRow.submitted_at, ComplaintRow.reference_number)
        this_submission = tuple_(this.submitted_at, this.reference_number)
        similar_of_the_same_customer = (
            select(ComplaintRow.complaint_id)
            .join(other, other.complaint_id == ComplaintRow.complaint_id)
            .join(own, and_(own.complaint_id == complaint_id, own.embedding_encoder_name == other.embedding_encoder_name))
            .where(ComplaintRow.customer_account_id == this.customer_account_id, 1 - distance >= minimum_similarity)
        )
        nearest_earlier = self._session.scalar(
            similar_of_the_same_customer.where(order_of_submission < this_submission)
            .order_by(distance, ComplaintRow.submitted_at).limit(1)
        )
        self._session.execute(
            update(ComplaintRow).where(ComplaintRow.complaint_id == complaint_id)
            .values(possible_duplicate_of_complaint_id=nearest_earlier)
        )
        later_without_mark = list(self._session.scalars(similar_of_the_same_customer.where(
            order_of_submission > this_submission, ComplaintRow.possible_duplicate_of_complaint_id.is_(None)
        )))
        if later_without_mark:
            self._session.execute(
                update(ComplaintRow).where(ComplaintRow.complaint_id.in_(later_without_mark))
                .values(possible_duplicate_of_complaint_id=complaint_id)
            )

    def list_complaints_without_text_embedding(self) -> list[ComplaintTextToEmbed]:
        rows = self._session.execute(
            select(ComplaintRow.complaint_id, ComplaintRow.complaint_title, ComplaintRow.complaint_description)
            .outerjoin(ComplaintTextEmbeddingRow, ComplaintTextEmbeddingRow.complaint_id == ComplaintRow.complaint_id)
            .where(ComplaintTextEmbeddingRow.complaint_id.is_(None))
            .order_by(ComplaintRow.submitted_at)
        ).all()
        return [ComplaintTextToEmbed(row.complaint_id, row.complaint_title, row.complaint_description) for row in rows]
