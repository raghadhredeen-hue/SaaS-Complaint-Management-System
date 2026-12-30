"""The text embedding of a complaint computed on request (FR-35, ADR-012): for the complaints submitted before
embeddings existed, or whose embedding is missing. A new complaint gets its embedding in `AIAnalysisCompleted`.

`ComplaintTextEmbeddingRequested` (Core Service → AI Microservice) carries only the title and the description,
like `ComplaintCreated`; `ComplaintTextEmbeddingComputed` (AI → Core) carries the embedding and the encoder that
computed it, since only embeddings of the same encoder can be compared.
"""

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

COMPLAINT_TEXT_EMBEDDING_SCHEMA_VERSION = 1


class ComplaintTextEmbeddingRequested(BaseModel):
    model_config = ConfigDict(frozen=True)

    schema_version: int = COMPLAINT_TEXT_EMBEDDING_SCHEMA_VERSION
    tenant_id: UUID
    complaint_id: UUID
    complaint_title: str
    complaint_description: str


class ComplaintTextEmbeddingComputed(BaseModel):
    model_config = ConfigDict(frozen=True)

    schema_version: int = COMPLAINT_TEXT_EMBEDDING_SCHEMA_VERSION
    tenant_id: UUID
    complaint_id: UUID
    complaint_text_embedding: list[float] = Field(min_length=1)
    embedding_encoder_name: str = Field(min_length=1)
