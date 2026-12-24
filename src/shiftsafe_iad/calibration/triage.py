"""Matched-workload review controls for selective anomaly decisions."""

from __future__ import annotations

import numpy as np


def _reference_review_mask(review: np.ndarray) -> np.ndarray:
    mask = np.asarray(review, dtype=bool)
    if mask.ndim != 1 or mask.size == 0:
        raise ValueError("reference_review must be a non-empty one-dimensional mask.")
    return mask


def matched_random_review_masks(
    reference_review: np.ndarray,
    repeats: int,
    generator: np.random.Generator,
) -> np.ndarray:
    """Draw review masks with exactly the reference automatic count."""

    reference = _reference_review_mask(reference_review)
    if repeats <= 0:
        raise ValueError("repeats must be positive.")
    automatic_count = int((~reference).sum())
    review = np.ones((repeats, len(reference)), dtype=bool)
    if automatic_count == 0:
        return review
    order = np.argsort(
        generator.random((repeats, len(reference))),
        axis=1,
        kind="stable",
    )
    rows = np.arange(repeats)[:, None]
    review[rows, order[:, :automatic_count]] = False
    return review


def matched_score_margin_review_masks(
    p_values: np.ndarray,
    alpha: float,
    automatic_count: int,
) -> np.ndarray:
    """Automate the decisions farthest from the p-value decision boundary."""

    values = np.asarray(p_values, dtype=np.float64)
    if values.ndim != 2 or values.shape[1] == 0:
        raise ValueError("p_values must have shape (repeats, samples).")
    if not np.all(np.isfinite(values)) or np.any((values < 0) | (values > 1)):
        raise ValueError("p_values must be finite and lie in [0, 1].")
    if not 0 < alpha < 1:
        raise ValueError("alpha must lie in (0, 1).")
    if not 0 <= automatic_count <= values.shape[1]:
        raise ValueError("automatic_count must lie in [0, num_samples].")

    review = np.ones(values.shape, dtype=bool)
    if automatic_count == 0:
        return review

    # Normalize each side so p=0 and p=1 are equally far from the boundary.
    confidence = np.where(
        values <= alpha,
        (alpha - values) / alpha,
        (values - alpha) / (1 - alpha),
    )
    order = np.argsort(-confidence, axis=1, kind="stable")
    rows = np.arange(values.shape[0])[:, None]
    review[rows, order[:, :automatic_count]] = False
    return review
