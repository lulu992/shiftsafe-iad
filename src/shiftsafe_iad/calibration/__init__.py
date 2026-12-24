"""Calibration and support diagnostics for ShiftSafe-IAD."""

from .conformal import (
    effective_sample_size,
    randomized_weighted_conformal_p_values,
    weighted_conformal_threshold,
)
from .review import review_reason_breakdown
from .triage import matched_random_review_masks, matched_score_margin_review_masks
from .weighted_kde import select_loo_bandwidth, weighted_kde_tail_probability

__all__ = [
    "effective_sample_size",
    "randomized_weighted_conformal_p_values",
    "matched_random_review_masks",
    "matched_score_margin_review_masks",
    "review_reason_breakdown",
    "select_loo_bandwidth",
    "weighted_conformal_threshold",
    "weighted_kde_tail_probability",
]
