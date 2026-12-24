"""Auditable decomposition of manual-review routing reasons."""

from __future__ import annotations

from typing import Any

import numpy as np


_EXCLUSIVE_COMBINATIONS = (
    ("none", False, False, False),
    ("resolution_only", True, False, False),
    ("ess_only", False, True, False),
    ("local_support_only", False, False, True),
    ("resolution_ess", True, True, False),
    ("resolution_local_support", True, False, True),
    ("ess_local_support", False, True, True),
    ("resolution_ess_local_support", True, True, True),
)


def _rate(count: int, denominator: int) -> float | None:
    return float(count / denominator) if denominator else None


def _one_dimensional(name: str, values: np.ndarray) -> np.ndarray:
    array = np.asarray(values)
    if array.ndim != 1:
        raise ValueError(f"{name} must be one-dimensional.")
    return array


def review_reason_breakdown(
    labels: np.ndarray,
    resolution_review: np.ndarray,
    ess_review: np.ndarray,
    local_support_review: np.ndarray,
    *,
    full_review: np.ndarray | None = None,
) -> dict[str, Any]:
    """Count marginal and mutually exclusive manual-review reasons by class."""

    labels_array = _one_dimensional("labels", labels)
    if not len(labels_array):
        raise ValueError("labels must not be empty.")
    if not np.isin(labels_array, (0, 1)).all():
        raise ValueError("labels must contain only binary values 0 and 1.")

    reason_arrays: dict[str, np.ndarray] = {}
    for name, values in (
        ("resolution", resolution_review),
        ("ess", ess_review),
        ("local_support", local_support_review),
    ):
        array = _one_dimensional(name, values)
        if array.shape != labels_array.shape:
            raise ValueError(f"{name} and labels must have equal shape.")
        reason_arrays[name] = array.astype(bool, copy=False)

    review_union = np.logical_or.reduce(tuple(reason_arrays.values()))
    if full_review is not None:
        expected = _one_dimensional("full_review", full_review)
        if expected.shape != labels_array.shape:
            raise ValueError("full_review and labels must have equal shape.")
        if not np.array_equal(review_union, expected.astype(bool, copy=False)):
            raise ValueError("full_review does not equal the union of review reasons.")

    strata_masks = {
        "all": np.ones(len(labels_array), dtype=bool),
        "normal": labels_array == 0,
        "anomalous": labels_array == 1,
    }
    strata: dict[str, Any] = {}
    for stratum_name, stratum_mask in strata_masks.items():
        denominator = int(stratum_mask.sum())
        reviewed_count = int((review_union & stratum_mask).sum())
        marginal = {}
        for reason_name, reason_mask in reason_arrays.items():
            count = int((reason_mask & stratum_mask).sum())
            marginal[reason_name] = {
                "count": count,
                "rate": _rate(count, denominator),
            }

        exclusive = {}
        for name, resolution, ess, local_support in _EXCLUSIVE_COMBINATIONS:
            combination = (
                (reason_arrays["resolution"] == resolution)
                & (reason_arrays["ess"] == ess)
                & (reason_arrays["local_support"] == local_support)
                & stratum_mask
            )
            count = int(combination.sum())
            exclusive[name] = {
                "count": count,
                "rate": _rate(count, denominator),
            }

        if sum(item["count"] for item in exclusive.values()) != denominator:
            raise RuntimeError("Exclusive review reasons do not partition the stratum.")
        if reviewed_count != denominator - exclusive["none"]["count"]:
            raise RuntimeError("Review union is inconsistent with exclusive reasons.")

        strata[stratum_name] = {
            "denominator": denominator,
            "reviewed_count": reviewed_count,
            "reviewed_rate": _rate(reviewed_count, denominator),
            "marginal": marginal,
            "exclusive": exclusive,
        }

    return {
        "schema_version": 1,
        "reason_order": ["resolution", "ess", "local_support"],
        "union_definition": "resolution OR ess OR local_support",
        "strata": strata,
    }
