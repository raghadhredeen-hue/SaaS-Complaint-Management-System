"""The shared text encoder: one per encoder name, loaded once for every tenant (ADR-006, D9).

Each tenant's classifier layer records the encoder it was trained on (`encoder_name`),
and is used only with that encoder:
- `arabert:<model id or folder>`: AraBERT (for example `arabert:aubmindlab/bert-base-arabertv02`),
  the mean of its last hidden states over the words of the text. Needs the optional
  `arabert` dependencies (torch, transformers) and the model, from Hugging Face or a folder.
- `token-hashing`: the words of the text hashed into a fixed vector. Not a language model:
  it lets the whole training and classification pipeline run without the model download
  (tests, a machine without internet). A layer trained on it says so in its name.

Every vector is scaled to length 1, so the layer sees texts of any length alike.
"""

import hashlib
from collections.abc import Sequence
from functools import cache
from typing import Protocol

import numpy as np

from ai_microservice.text_preprocessing.arabic_word_forms import word_forms

ARABERT_ENCODER_PREFIX = "arabert:"
TOKEN_HASHING_ENCODER_NAME = "token-hashing"
TOKEN_HASHING_DIMENSIONS = 1024
_ARABERT_MAXIMUM_TOKENS = 256
_ARABERT_BATCH_SIZE = 16


class TextEncoder(Protocol):
    @property
    def encoder_name(self) -> str: ...

    def encode(self, normalized_texts: Sequence[str]) -> np.ndarray:
        """One row per text, each of length 1 (float32)."""
        ...


class TokenHashingTextEncoder:
    """Each word form of the text adds 1 at a place given by its hash (blake2b, the same on every machine)."""

    encoder_name = TOKEN_HASHING_ENCODER_NAME

    def encode(self, normalized_texts: Sequence[str]) -> np.ndarray:
        vectors = np.zeros((len(normalized_texts), TOKEN_HASHING_DIMENSIONS), dtype=np.float32)
        for row, text in enumerate(normalized_texts):
            for word in text.split():
                for form in word_forms(word):
                    digest = hashlib.blake2b(form.encode("utf-8"), digest_size=8).digest()
                    vectors[row, int.from_bytes(digest, "big") % TOKEN_HASHING_DIMENSIONS] += 1.0
        return _unit_rows(vectors)


class ArabertTextEncoder:
    """AraBERT through `transformers`, imported only when an AraBERT layer is used."""

    def __init__(self, model_id_or_folder: str) -> None:
        try:
            import torch
            from transformers import AutoModel, AutoTokenizer
        except ImportError as error:
            raise RuntimeError(
                "AraBERT needs torch and transformers: pip install -e 'ai_microservice[arabert]'."
            ) from error
        self._torch = torch
        self._model_id_or_folder = model_id_or_folder
        self._tokenizer = AutoTokenizer.from_pretrained(model_id_or_folder)
        self._model = AutoModel.from_pretrained(model_id_or_folder)
        self._model.eval()

    @property
    def encoder_name(self) -> str:
        return ARABERT_ENCODER_PREFIX + self._model_id_or_folder

    def encode(self, normalized_texts: Sequence[str]) -> np.ndarray:
        rows = []
        with self._torch.no_grad():
            for start in range(0, len(normalized_texts), _ARABERT_BATCH_SIZE):
                batch = self._tokenizer(
                    list(normalized_texts[start:start + _ARABERT_BATCH_SIZE]),
                    padding=True, truncation=True, max_length=_ARABERT_MAXIMUM_TOKENS, return_tensors="pt",
                )
                hidden = self._model(**batch).last_hidden_state
                mask = batch["attention_mask"].unsqueeze(-1).to(hidden.dtype)
                rows.append(((hidden * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1)).numpy())
        return _unit_rows(np.concatenate(rows).astype(np.float32))


@cache
def shared_text_encoder(encoder_name: str) -> TextEncoder:
    """The one encoder of this name in the process, loaded on first use."""
    if encoder_name == TOKEN_HASHING_ENCODER_NAME:
        return TokenHashingTextEncoder()
    if encoder_name.startswith(ARABERT_ENCODER_PREFIX):
        return ArabertTextEncoder(encoder_name.removeprefix(ARABERT_ENCODER_PREFIX))
    raise ValueError(f"Unknown text encoder: {encoder_name!r}")


def _unit_rows(vectors: np.ndarray) -> np.ndarray:
    lengths = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.where(lengths == 0, 1, lengths)
