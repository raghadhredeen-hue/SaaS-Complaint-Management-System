from uuid import uuid4

import numpy as np
import pytest

from ai_microservice.classification.arabert_encoder_loading import (
    TOKEN_HASHING_DIMENSIONS,
    TokenHashingTextEncoder,
    shared_text_encoder,
)
from ai_microservice.classification.tenant_classifier_layer import load_tenant_classifier_layer
from ai_microservice.tests.classification.tenant_layer_fixtures import billing_and_support_layer


def test_a_saved_layer_is_read_back_the_same_without_pickle(tmp_path) -> None:
    layer = billing_and_support_layer("north-telecom", uuid4(), uuid4(), "north-telecom-v1")
    layer.save(tmp_path / "layer")
    loaded = load_tenant_classifier_layer(tmp_path / "layer")
    assert (loaded.tenant_slug, loaded.encoder_name, loaded.department_ids, loaded.model_version, loaded.trained_on) == (
        layer.tenant_slug, layer.encoder_name, layer.department_ids, layer.model_version, layer.trained_on,
    )
    assert np.array_equal(loaded.weights, layer.weights) and np.array_equal(loaded.bias, layer.bias)


def test_a_head_that_does_not_match_its_departments_is_refused(tmp_path) -> None:
    layer = billing_and_support_layer("north-telecom", uuid4(), uuid4(), "v1")
    layer.save(tmp_path / "layer")
    np.savez(tmp_path / "layer" / "head.npz", weights=np.zeros((2, 3)), bias=np.zeros(3))
    with pytest.raises(ValueError):
        load_tenant_classifier_layer(tmp_path / "layer")


def test_token_hashing_is_the_same_everywhere_and_of_length_one() -> None:
    first = TokenHashingTextEncoder().encode(["فاتوره مكرره", "انقطع الانترنت", ""])
    second = TokenHashingTextEncoder().encode(["فاتوره مكرره", "انقطع الانترنت", ""])
    assert first.shape == (3, TOKEN_HASHING_DIMENSIONS)
    assert np.array_equal(first, second)
    assert np.linalg.norm(first[0]) == pytest.approx(1.0) and np.linalg.norm(first[2]) == 0.0
    # a proclitic does not change the word: "بالفاتوره" shares the form "فاتوره"
    assert float(TokenHashingTextEncoder().encode(["بالفاتوره"])[0] @ first[0]) > 0


def test_the_encoder_of_a_name_is_loaded_once_and_unknown_names_are_refused() -> None:
    assert shared_text_encoder("token-hashing") is shared_text_encoder("token-hashing")
    with pytest.raises(ValueError):
        shared_text_encoder("word2vec")
