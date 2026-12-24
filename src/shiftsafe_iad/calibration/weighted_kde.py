"""Continuous weighted-KDE anomaly-score tail probabilities.

This implements the Gaussian-kernel construction in Hennhofer and Preisach
(2026). The resulting values are smooth surrogates, not finite-sample-valid
conformal p-values.
"""

from __future__ import annotations

import math
from typing import Iterable

import numpy as np

from .conformal import _positive_finite, effective_sample_size


def _scores(values: Iterable[float], name: str) -> np.ndarray:
    array = np.asarray(list(values), dtype=np.float64).reshape(-1)
    if not len(array):
        raise ValueError(f"{name} must not be empty.")
    if not np.isfinite(array).all():
        raise ValueError(f"{name} must be finite.")
    return array


def _weighted_scale(scores: np.ndarray, weights: np.ndarray) -> float:
    normalized = weights / weights.sum()
    mean = float(np.dot(normalized, scores))
    variance = float(np.dot(normalized, np.square(scores - mean)))
    scale = math.sqrt(max(variance, 0.0))
    if scale <= np.finfo(np.float64).eps:
        scale = max(float(np.max(np.abs(scores))), 1.0) * 1e-3
    return scale


def select_loo_bandwidth(
    calibration_scores: Iterable[float],
    calibration_weights: Iterable[float],
    *,
    grid_size: int = 61,
    factor_min: float = 10**-1.5,
    factor_max: float = 10**1.5,
) -> float:
    """Select a Gaussian bandwidth by weighted leave-one-out likelihood."""

    scores = _scores(calibration_scores, "calibration_scores")
    weights = _positive_finite(calibration_weights, "calibration_weights")
    if len(scores) != len(weights):
        raise ValueError("Calibration scores and weights must have equal length.")
    if len(scores) < 2:
        raise ValueError("At least two calibration scores are required.")
    if grid_size < 3 or not 0 < factor_min < factor_max:
        raise ValueError("Invalid bandwidth grid.")

    n_eff = effective_sample_size(weights)
    reference = 1.06 * _weighted_scale(scores, weights) * n_eff ** (-0.2)
    candidates = reference * np.geomspace(factor_min, factor_max, grid_size)
    differences = scores[:, None] - scores[None, :]
    total_weight = float(weights.sum())
    leave_one_out_mass = total_weight - weights
    if np.any(leave_one_out_mass <= 0):
        raise ValueError("Leave-one-out calibration mass must be positive.")

    best_bandwidth = float(candidates[0])
    best_objective = -math.inf
    likelihood_weights = weights / total_weight
    normalizer = math.sqrt(2 * math.pi)
    tiny = np.finfo(np.float64).tiny
    for bandwidth in candidates:
        kernels = np.exp(-0.5 * np.square(differences / bandwidth))
        np.fill_diagonal(kernels, 0.0)
        density = (kernels @ weights) / (
            bandwidth * normalizer * leave_one_out_mass
        )
        objective = float(
            np.dot(likelihood_weights, np.log(np.maximum(density, tiny)))
        )
        if objective > best_objective:
            best_objective = objective
            best_bandwidth = float(bandwidth)
    return best_bandwidth


def weighted_kde_tail_probability(
    calibration_scores: Iterable[float],
    calibration_weights: Iterable[float],
    query_scores: Iterable[float],
    bandwidth: float,
) -> np.ndarray:
    """Return Gaussian weighted-KDE right-tail probabilities for queries."""

    scores = _scores(calibration_scores, "calibration_scores")
    weights = _positive_finite(calibration_weights, "calibration_weights")
    queries = _scores(query_scores, "query_scores")
    if len(scores) != len(weights):
        raise ValueError("Calibration scores and weights must have equal length.")
    if not math.isfinite(bandwidth) or bandwidth <= 0:
        raise ValueError("bandwidth must be strictly positive and finite.")

    normalized = weights / weights.sum()
    standardized = (queries[:, None] - scores[None, :]) / bandwidth
    survival = np.fromiter(
        (0.5 * math.erfc(value / math.sqrt(2.0)) for value in standardized.flat),
        dtype=np.float64,
        count=standardized.size,
    ).reshape(standardized.shape)
    return np.clip(survival @ normalized, 0.0, 1.0)
