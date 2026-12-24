"""Weighted split-conformal primitives."""

from __future__ import annotations

import math
from typing import Iterable

import numpy as np


def _positive_finite(values: Iterable[float], name: str) -> np.ndarray:
    array = np.asarray(list(values), dtype=np.float64).reshape(-1)
    if not len(array):
        raise ValueError(f"{name} must not be empty.")
    if not np.isfinite(array).all():
        raise ValueError(f"{name} must be finite.")
    if (array <= 0).any():
        raise ValueError(f"{name} must be strictly positive.")
    return array


def effective_sample_size(weights: Iterable[float]) -> float:
    """Return Kish effective sample size for positive importance weights."""

    array = _positive_finite(weights, "weights")
    return float(array.sum() ** 2 / np.square(array).sum())


def weighted_conformal_threshold(
    calibration_scores: Iterable[float],
    calibration_weights: Iterable[float],
    query_weight: float,
    alpha: float,
) -> float:
    """Return the query-aware weighted conformal anomaly threshold.

    The target query contributes its importance weight at positive infinity.
    An infinite result means the requested coverage is unsupported by the
    available weighted calibration mass and should be routed to review.
    """

    scores = np.asarray(list(calibration_scores), dtype=np.float64).reshape(-1)
    weights = _positive_finite(calibration_weights, "calibration_weights")
    if len(scores) != len(weights):
        raise ValueError("Calibration scores and weights must have equal length.")
    if not np.isfinite(scores).all():
        raise ValueError("calibration_scores must be finite.")
    if not math.isfinite(query_weight) or query_weight <= 0:
        raise ValueError("query_weight must be strictly positive and finite.")
    if not 0 < alpha < 1:
        raise ValueError("alpha must be between 0 and 1.")

    order = np.argsort(scores, kind="stable")
    sorted_scores = scores[order]
    cumulative = np.cumsum(weights[order])
    calibration_mass = float(cumulative[-1])
    required_mass = (1 - alpha) * (calibration_mass + query_weight)
    tolerance = np.finfo(np.float64).eps * max(1.0, calibration_mass) * 16
    if required_mass > calibration_mass + tolerance:
        return math.inf
    index = int(np.searchsorted(cumulative, required_mass, side="left"))
    return float(sorted_scores[index])


def randomized_weighted_conformal_p_values(
    calibration_scores: Iterable[float],
    calibration_weights: Iterable[float],
    query_scores: Iterable[float],
    query_weights: Iterable[float],
    uniforms: Iterable[float],
) -> np.ndarray:
    """Return randomized upper-tail weighted conformal anomaly p-values.

    Larger scores are treated as more anomalous. The query mass and exact-tie
    calibration mass are randomized together, following the smoothed weighted
    conformal construction (the upper-tail analogue of Eq. 4 in Jin and Candes,
    Biometrika 2026). Callers supply the uniforms so experiments can use fixed
    seeds and report randomization sensitivity.
    """

    scores = np.asarray(list(calibration_scores), dtype=np.float64).reshape(-1)
    weights = _positive_finite(calibration_weights, "calibration_weights")
    queries = np.asarray(list(query_scores), dtype=np.float64).reshape(-1)
    query_weight_array = _positive_finite(query_weights, "query_weights")
    uniform_array = np.asarray(list(uniforms), dtype=np.float64).reshape(-1)
    if len(scores) != len(weights):
        raise ValueError("Calibration scores and weights must have equal length.")
    if not (len(queries) == len(query_weight_array) == len(uniform_array)):
        raise ValueError("Query scores, weights, and uniforms must have equal length.")
    if not np.isfinite(scores).all() or not np.isfinite(queries).all():
        raise ValueError("Calibration and query scores must be finite.")
    if not np.isfinite(uniform_array).all() or (
        (uniform_array < 0) | (uniform_array > 1)
    ).any():
        raise ValueError("uniforms must be finite values in [0, 1].")

    comparison = scores[:, None] - queries[None, :]
    strict_upper_mass = ((comparison > 0) * weights[:, None]).sum(axis=0)
    tie_mass = ((comparison == 0) * weights[:, None]).sum(axis=0)
    denominator = weights.sum() + query_weight_array
    return (
        strict_upper_mass
        + uniform_array * (tie_mass + query_weight_array)
    ) / denominator
