"""The tenant's layer: a softmax head trained on the frozen shared encoder's vectors (ADR-006, the choice of v1).

Multinomial logistic regression with a small L2 penalty, by full-batch gradient descent:
the same data gives the same head on every machine. It trains in seconds on a normal CPU;
the encoder itself is not changed (no GPU needed).
"""

import numpy as np

LEARNING_RATE = 0.5
ITERATIONS = 6000  # 600 stopped early: South Bank's head fitted 86.4% of its AraBERT training texts (step 16)
L2_PENALTY = 1e-3


def train_softmax_head(encoded_texts: np.ndarray, department_indexes: list[int], department_count: int) -> tuple[np.ndarray, np.ndarray]:
    """(weights: encoder size × departments, bias: departments)."""
    count, size = encoded_texts.shape
    targets = np.eye(department_count, dtype=np.float32)[np.asarray(department_indexes)]
    weights = np.zeros((size, department_count), dtype=np.float32)
    bias = np.zeros(department_count, dtype=np.float32)
    for _ in range(ITERATIONS):
        logits = encoded_texts @ weights + bias
        logits -= logits.max(axis=1, keepdims=True)
        probabilities = np.exp(logits)
        probabilities /= probabilities.sum(axis=1, keepdims=True)
        gradient = (probabilities - targets) / count
        weights -= LEARNING_RATE * (encoded_texts.T @ gradient + L2_PENALTY * weights)
        bias -= LEARNING_RATE * gradient.sum(axis=0)
    return weights.astype(np.float32), bias.astype(np.float32)
