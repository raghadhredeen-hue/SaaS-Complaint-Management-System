"""`ComplaintTextEmbedder`: the text embedding of a complaint, for finding similar complaints (FR-35, ADR-012).

The embedding is the shared encoder's vector of the normalized title and description (the
same text the classifier reads), scaled to length 1, so Core Service compares embeddings by
cosine distance. The encoder is chosen by `COMPLAINT_TEXT_EMBEDDING_ENCODER`, by the same
names as the classifier layers: `token-hashing` by default (no model download; it compares
words, not meaning), or `arabert:<model>` once AraBERT can be loaded. Every embedding
carries its encoder's name: Core Service never compares embeddings of different encoders.
"""

import os
from collections.abc import Callable
from dataclasses import dataclass

from message_broker import ComplaintTextEmbeddingComputed, ComplaintTextEmbeddingRequested

from ai_microservice.classification.arabert_encoder_loading import (
    TOKEN_HASHING_ENCODER_NAME,
    TextEncoder,
    shared_text_encoder,
)

COMPLAINT_TEXT_EMBEDDING_ENCODER_VARIABLE = "COMPLAINT_TEXT_EMBEDDING_ENCODER"


@dataclass(frozen=True, slots=True)
class ComplaintTextEmbedding:
    values: list[float]
    encoder_name: str


class ComplaintTextEmbedder:
    def __init__(self, text_encoder: TextEncoder) -> None:
        self._encoder = text_encoder

    def embed(self, normalized_text: str) -> ComplaintTextEmbedding:
        [vector] = self._encoder.encode([normalized_text])
        return ComplaintTextEmbedding([float(value) for value in vector], self._encoder.encoder_name)


def complaint_text_embedder_from_environment() -> ComplaintTextEmbedder:
    return ComplaintTextEmbedder(
        shared_text_encoder(os.environ.get(COMPLAINT_TEXT_EMBEDDING_ENCODER_VARIABLE, TOKEN_HASHING_ENCODER_NAME))
    )


def complaint_text_of(complaint_title: str, complaint_description: str, normalize_text: Callable[[str], str]) -> str:
    """The text that is classified and embedded: the title, then the description, normalized (FR-11)."""
    return normalize_text(f"{complaint_title}\n{complaint_description}")


def embedding_computed_for(
    requested: ComplaintTextEmbeddingRequested, embedder: ComplaintTextEmbedder, normalize_text: Callable[[str], str]
) -> ComplaintTextEmbeddingComputed:
    """The answer to an embedding requested for an older complaint (no classification, no priority)."""
    embedding = embedder.embed(complaint_text_of(requested.complaint_title, requested.complaint_description, normalize_text))
    return ComplaintTextEmbeddingComputed(
        tenant_id=requested.tenant_id, complaint_id=requested.complaint_id,
        complaint_text_embedding=embedding.values, embedding_encoder_name=embedding.encoder_name,
    )
