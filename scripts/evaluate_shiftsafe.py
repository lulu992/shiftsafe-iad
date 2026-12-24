#!/usr/bin/env python3
"""Evaluate ordinary and support-gated weighted conformal calibration."""

from __future__ import annotations

import argparse
from dataclasses import replace
import json
import math
import os
import re
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.metrics import roc_auc_score

from shiftsafe_iad.calibration.conformal import (
    effective_sample_size,
    randomized_weighted_conformal_p_values,
    weighted_conformal_threshold,
)
from shiftsafe_iad.calibration.density_ratio import (
    crossfit_density_ratio,
    local_source_support,
)
from shiftsafe_iad.calibration.review import review_reason_breakdown
from shiftsafe_iad.calibration.triage import (
    matched_random_review_masks,
    matched_score_margin_review_masks,
)
from shiftsafe_iad.calibration.weighted_kde import (
    select_loo_bandwidth,
    weighted_kde_tail_probability,
)


REMOTE_ROOT = os.environ.get("SHIFTSAFE_REMOTE_ROOT", "/workspace").rstrip("/") + "/"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--min-ess-ratio", type=float, default=0.3)
    parser.add_argument("--support-quantile", type=float, default=0.95)
    parser.add_argument("--neighbors", type=int, default=5)
    parser.add_argument("--pca-components", type=int, default=32)
    parser.add_argument("--weight-clip-min", type=float, default=0.05)
    parser.add_argument("--weight-clip-max", type=float, default=20.0)
    parser.add_argument(
        "--target-pool-mode",
        choices=("mixed", "score_trimmed", "oracle_normal", "prospective"),
        default="mixed",
    )
    parser.add_argument("--target-reference-fraction", type=float, default=0.5)
    parser.add_argument("--randomization-repeats", type=int, default=256)
    parser.add_argument(
        "--analysis-tag",
        default="",
        help="Optional safe suffix for alpha/weight/support ablation outputs.",
    )
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def load_npz(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as archive:
        return {name: archive[name] for name in archive.files}


def safe_rate(numerator: int, denominator: int) -> float | None:
    return float(numerator / denominator) if denominator else None


def operational_metrics(
    labels: np.ndarray,
    scores: np.ndarray,
    thresholds: np.ndarray,
    review: np.ndarray,
    alpha: float,
) -> dict[str, Any]:
    normal = labels == 0
    anomalous = labels == 1
    automatic = ~review
    flagged = automatic & (scores > thresholds)
    missed = automatic & anomalous & ~flagged
    false_alarm = automatic & normal & flagged
    auto_normal = automatic & normal
    auto_anomalous = automatic & anomalous
    normal_total = int(normal.sum())
    anomaly_total = int(anomalous.sum())
    normal_error_rate = safe_rate(int(false_alarm.sum()), normal_total)
    empirical_coverage = (
        None if normal_error_rate is None else float(1 - normal_error_rate)
    )
    return {
        "num_images": int(len(labels)),
        "normal_images": normal_total,
        "anomalous_images": anomaly_total,
        "review_count": int(review.sum()),
        "review_rate": float(review.mean()),
        "automatic_coverage": float(automatic.mean()),
        "false_alarm_count": int(false_alarm.sum()),
        "false_alarm_rate_total_normal": normal_error_rate,
        "false_alarm_rate_auto_normal": safe_rate(
            int(false_alarm.sum()), int(auto_normal.sum())
        ),
        "miss_count": int(missed.sum()),
        "miss_rate_total_anomalous": safe_rate(int(missed.sum()), anomaly_total),
        "miss_rate_auto_anomalous": safe_rate(
            int(missed.sum()), int(auto_anomalous.sum())
        ),
        "reviewed_anomaly_rate": safe_rate(
            int((review & anomalous).sum()), anomaly_total
        ),
        "empirical_normal_coverage_review_as_safe": empirical_coverage,
        "coverage_gap_review_as_safe": (
            None
            if empirical_coverage is None
            else float(empirical_coverage - (1 - alpha))
        ),
    }


def operational_metrics_from_flags(
    labels: np.ndarray,
    flagged: np.ndarray,
    review: np.ndarray,
    alpha: float,
) -> dict[str, Any]:
    """Apply the operational contract to p-value-based decisions."""

    return operational_metrics(
        labels,
        flagged.astype(np.float64),
        np.full(len(flagged), 0.5, dtype=np.float64),
        review,
        alpha,
    )


def distribution_summary(values: np.ndarray) -> dict[str, float]:
    return {
        "mean": float(values.mean()),
        "std": float(values.std(ddof=0)),
        "p05": float(np.quantile(values, 0.05)),
        "p50": float(np.quantile(values, 0.50)),
        "p95": float(np.quantile(values, 0.95)),
    }


def optional_distribution_summary(
    values: np.ndarray,
) -> dict[str, float | int] | None:
    """Summarize finite repetitions and expose missing selective denominators."""

    finite = np.asarray(values, dtype=np.float64)
    finite = finite[np.isfinite(finite)]
    if finite.size == 0:
        return None
    return {
        **distribution_summary(finite),
        "valid_repeats": int(finite.size),
    }


def randomized_decision_summary(
    labels: np.ndarray,
    flagged: np.ndarray,
    review: np.ndarray | None = None,
) -> dict[str, Any]:
    """Summarize repeated randomized conformal decisions."""

    normal = labels == 0
    anomalous = labels == 1
    if not normal.any() or not anomalous.any():
        raise ValueError("Randomization summary requires both classes.")
    flags = np.asarray(flagged, dtype=bool)
    if flags.ndim != 2 or flags.shape[1] != len(labels):
        raise ValueError("flagged must have shape (repeats, samples).")
    if review is None:
        review_matrix = np.zeros(flags.shape, dtype=bool)
    else:
        review_array = np.asarray(review, dtype=bool)
        if review_array.shape == labels.shape:
            review_matrix = np.broadcast_to(review_array, flags.shape)
        elif review_array.shape == flags.shape:
            review_matrix = review_array
        else:
            raise ValueError(
                "review must match labels or randomized flagged decisions."
            )
    automatic = ~review_matrix
    automatic_flags = flags & automatic
    false_alarm_count = automatic_flags[:, normal].sum(axis=1)
    miss_count = ((~flags) & automatic)[:, anomalous].sum(axis=1)
    automatic_normal_count = automatic[:, normal].sum(axis=1)
    automatic_anomalous_count = automatic[:, anomalous].sum(axis=1)
    false_alarm = false_alarm_count / int(normal.sum())
    miss = miss_count / int(anomalous.sum())
    selective_false_alarm = np.divide(
        false_alarm_count,
        automatic_normal_count,
        out=np.full(flags.shape[0], np.nan, dtype=np.float64),
        where=automatic_normal_count > 0,
    )
    selective_miss = np.divide(
        miss_count,
        automatic_anomalous_count,
        out=np.full(flags.shape[0], np.nan, dtype=np.float64),
        where=automatic_anomalous_count > 0,
    )
    automatic_coverage = automatic.mean(axis=1)
    return {
        "automatic_coverage": float(automatic_coverage.mean()),
        "review_rate": float(review_matrix.mean()),
        "automatic_coverage_distribution": distribution_summary(
            automatic_coverage
        ),
        "automatic_normal_coverage": distribution_summary(
            automatic[:, normal].mean(axis=1)
        ),
        "automatic_anomalous_coverage": distribution_summary(
            automatic[:, anomalous].mean(axis=1)
        ),
        "flag_rate": distribution_summary(automatic_flags.mean(axis=1)),
        "false_alarm_rate_total_normal": distribution_summary(false_alarm),
        "false_alarm_rate_auto_normal": optional_distribution_summary(
            selective_false_alarm
        ),
        "miss_rate_total_anomalous": distribution_summary(miss),
        "miss_rate_auto_anomalous": optional_distribution_summary(
            selective_miss
        ),
    }


def thresholds_for(
    calibration_scores: np.ndarray,
    calibration_weights: np.ndarray,
    target_weights: np.ndarray,
    alpha: float,
) -> np.ndarray:
    return np.asarray(
        [
            weighted_conformal_threshold(
                calibration_scores,
                calibration_weights,
                float(query_weight),
                alpha,
            )
            for query_weight in target_weights
        ],
        dtype=np.float64,
    )


def calibration_weights_from_source(
    source_all: dict[str, np.ndarray],
    source_calibration: dict[str, np.ndarray],
    source_weights: np.ndarray,
) -> np.ndarray:
    by_path = {
        str(path): float(weight)
        for path, weight in zip(
            source_all["image_path"],
            source_weights,
            strict=True,
        )
    }
    missing = [
        str(path)
        for path in source_calibration["image_path"]
        if str(path) not in by_path
    ]
    if missing:
        raise RuntimeError(f"Calibration paths absent from source-all export: {missing[:3]}")
    return np.asarray(
        [by_path[str(path)] for path in source_calibration["image_path"]],
        dtype=np.float64,
    )


def select_target_reference(
    target: dict[str, np.ndarray],
    mode: str,
    fraction: float,
    seed: int = 0,
    shift: int = 0,
) -> np.ndarray:
    """Select the unlabeled density-ratio reference pool for an audit mode."""

    labels = target["gt_label"].astype(np.int8)
    if mode == "mixed":
        return np.ones(len(labels), dtype=bool)
    if mode == "oracle_normal":
        return labels == 0
    if not 0 < fraction <= 1:
        raise ValueError("target_reference_fraction must be in (0, 1].")
    if mode == "prospective":
        # Label- and score-free random split of the target batch: the reference
        # part only fits the density ratio, and only the disjoint remainder is
        # audited as queries, so no query is part of its own reference pool.
        keep = int(round(fraction * len(labels)))
        if not 0 < keep < len(labels):
            raise ValueError("prospective split needs non-empty reference and query sets.")
        order = np.random.default_rng(np.random.SeedSequence([seed, shift, 7349]))
        selected = np.zeros(len(labels), dtype=bool)
        selected[order.permutation(len(labels))[:keep]] = True
        return selected
    scores = target["pred_score"].astype(np.float64)
    keep = max(5, int(math.ceil(fraction * len(scores))))
    selected = np.zeros(len(scores), dtype=bool)
    selected[np.argsort(scores, kind="stable")[:keep]] = True
    return selected


def analysis_id(mode: str, fraction: float, tag: str = "") -> str:
    if mode == "score_trimmed":
        identifier = f"score-trimmed-f{int(round(100 * fraction))}"
    elif mode == "prospective":
        identifier = f"prospective-f{int(round(100 * fraction))}"
    else:
        identifier = mode.replace("_", "-")
    return f"{identifier}-{tag}" if tag else identifier


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def main() -> int:
    args = parse_args()
    if not str(args.run_dir.resolve()).startswith(REMOTE_ROOT):
        raise SystemExit(f"--run-dir must stay under {REMOTE_ROOT}")
    if not 0 < args.alpha < 1:
        raise SystemExit("--alpha must be between 0 and 1.")
    if not 0 < args.min_ess_ratio <= 1:
        raise SystemExit("--min-ess-ratio must be in (0, 1].")
    if not 0 < args.target_reference_fraction <= 1:
        raise SystemExit("--target-reference-fraction must be in (0, 1].")
    if args.randomization_repeats <= 0:
        raise SystemExit("--randomization-repeats must be positive.")
    if args.analysis_tag and re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9._-]*",
        args.analysis_tag,
    ) is None:
        raise SystemExit("--analysis-tag contains unsafe path characters.")

    embedding_root = args.run_dir / "embeddings"
    manifest = json.loads(
        (embedding_root / "manifest.json").read_text(encoding="utf-8")
    )
    source_calibration = load_npz(embedding_root / "source-calibration.npz")
    source_all = load_npz(embedding_root / "source-all.npz")
    if np.any(source_calibration["gt_label"] != 0):
        raise RuntimeError("Source calibration export contains anomalies.")
    calibration_scores = source_calibration["pred_score"].astype(np.float64)
    sample_sufficiency = len(calibration_scores) >= math.ceil(1 / args.alpha) - 1

    payload: dict[str, Any] = {
        "artifact_type": "offline_calibration_evaluation",
        "status": "running",
        "run_id": manifest["run_id"],
        "alpha": args.alpha,
        "min_ess_ratio": args.min_ess_ratio,
        "support_quantile": args.support_quantile,
        "neighbors": args.neighbors,
        "pca_components": args.pca_components,
        "weight_clip": [args.weight_clip_min, args.weight_clip_max],
        "target_pool_mode": args.target_pool_mode,
        "target_reference_fraction": (
            args.target_reference_fraction
            if args.target_pool_mode in ("score_trimmed", "prospective")
            else None
        ),
        "analysis_tag": args.analysis_tag or None,
        "randomized_conformal": {
            "construction": "upper_tail_smoothed_weighted_conformal_p_value",
            "repeats": args.randomization_repeats,
            "base_seed": args.seed,
            "role": (
                "finite-resolution comparator only; randomization does not "
                "repair low ESS or unsupported target features"
            ),
        },
        "source_calibration_size": int(len(calibration_scores)),
        "ordinary_finite_sample_sufficient": sample_sufficiency,
        "score_space": manifest.get(
            "score_space", "raw_pre_postprocessor_pred_score"
        ),
        "score_space_note": (
            "Operational calibration uses continuous raw detector scores. "
            "Benchmark AUROC in baseline result files uses Anomalib's "
            "source-range-normalized scores clipped to [0,1]."
        ),
        "protocol": (
            "Cross-fitted logistic density ratios on unlabeled source/target "
            "teacher features with target-side out-of-fold predictions; query "
            "mass at infinity; global ESS plus source-only kNN support gate."
        ),
        "weighted_kde_comparator": (
            "Gaussian weighted KDE with weighted leave-one-out likelihood "
            "bandwidth selection. Its continuous tail probabilities are "
            "asymptotic surrogates, not finite-sample-valid conformal p-values."
        ),
        "shifts": [],
    }
    output_root = args.run_dir / "shiftsafe" / analysis_id(
        args.target_pool_mode,
        args.target_reference_fraction,
        args.analysis_tag,
    )
    output_path = output_root / "result.json"
    atomic_json(output_path, payload)

    shift_keys = sorted(
        (key for key in manifest["files"] if key.startswith("shift_")),
        key=lambda key: int(key.split("_")[1]),
    )
    for shift_key in shift_keys:
        shift = int(shift_key.split("_")[1])
        target = load_npz(embedding_root / f"shift-{shift}.npz")
        reference_mask = select_target_reference(
            target,
            args.target_pool_mode,
            args.target_reference_fraction,
            seed=args.seed,
            shift=shift,
        )
        ratio = crossfit_density_ratio(
            source_all["feature"],
            target["feature"],
            target_reference_mask=reference_mask,
            pca_components=args.pca_components,
            weight_clip=(args.weight_clip_min, args.weight_clip_max),
            random_state=args.seed,
        )
        support = local_source_support(
            source_all["feature"],
            target["feature"],
            neighbors=args.neighbors,
            pca_components=args.pca_components,
            support_quantile=args.support_quantile,
        )
        reference_anomaly_fraction = float(
            target["gt_label"].astype(np.int8)[reference_mask].mean()
        )
        query_count = len(reference_mask)
        if args.target_pool_mode == "prospective":
            query = ~reference_mask
            query_count = int(query.sum())
            target = {
                key: value[query] if value.shape[:1] == query.shape else value
                for key, value in target.items()
            }
            ratio = replace(ratio, target_weights=ratio.target_weights[query])
            support = replace(
                support,
                target_distance=support.target_distance[query],
                supported=support.supported[query],
            )
        calibration_weights = calibration_weights_from_source(
            source_all,
            source_calibration,
            ratio.source_weights,
        )
        ess = effective_sample_size(calibration_weights)
        ess_ratio = ess / len(calibration_weights)

        ordinary_thresholds = thresholds_for(
            calibration_scores,
            np.ones_like(calibration_scores),
            np.ones(len(target["pred_score"]), dtype=np.float64),
            args.alpha,
        )
        weighted_thresholds = thresholds_for(
            calibration_scores,
            calibration_weights,
            ratio.target_weights,
            args.alpha,
        )
        kde_bandwidth = select_loo_bandwidth(
            calibration_scores,
            calibration_weights,
        )
        kde_p_values = weighted_kde_tail_probability(
            calibration_scores,
            calibration_weights,
            target["pred_score"].astype(np.float64),
            kde_bandwidth,
        )
        kde_flagged = kde_p_values <= args.alpha
        labels = target["gt_label"].astype(np.int8)
        scores = target["pred_score"].astype(np.float64)
        random_generator = np.random.default_rng(
            np.random.SeedSequence([args.seed, shift])
        )
        random_uniforms = random_generator.random(
            (args.randomization_repeats, len(scores))
        )
        ordinary_randomized_p = np.asarray(
            [
                randomized_weighted_conformal_p_values(
                    calibration_scores,
                    np.ones_like(calibration_scores),
                    scores,
                    np.ones(len(scores), dtype=np.float64),
                    uniforms,
                )
                for uniforms in random_uniforms
            ]
        )
        weighted_randomized_p = np.asarray(
            [
                randomized_weighted_conformal_p_values(
                    calibration_scores,
                    calibration_weights,
                    scores,
                    ratio.target_weights,
                    uniforms,
                )
                for uniforms in random_uniforms
            ]
        )
        ordinary_randomized_flagged = ordinary_randomized_p <= args.alpha
        weighted_randomized_flagged = weighted_randomized_p <= args.alpha
        ordinary_review = ~np.isfinite(ordinary_thresholds)
        weighted_review = ~np.isfinite(weighted_thresholds)
        global_ess_failure = ess_ratio < args.min_ess_ratio
        support_review = ~support.supported
        common_resolution_review = ordinary_review | weighted_review
        common_local_support_review = common_resolution_review | support_review
        full_review = common_local_support_review | global_ess_failure
        ess_review = np.full(len(labels), global_ess_failure, dtype=bool)
        randomized_ess_support_review = support_review | global_ess_failure
        automatic_count = int((~randomized_ess_support_review).sum())
        random_review = matched_random_review_masks(
            randomized_ess_support_review,
            args.randomization_repeats,
            np.random.default_rng(
                np.random.SeedSequence([args.seed, shift, 9173])
            ),
        )
        score_margin_review = matched_score_margin_review_masks(
            weighted_randomized_p,
            args.alpha,
            automatic_count,
        )
        decision_path = output_root / f"shift-{shift}-decisions.npz"
        with decision_path.open("wb") as handle:
            np.savez_compressed(
                handle,
                image_path=target["image_path"],
                gt_label=labels,
                pred_score=scores.astype(np.float32),
                density_ratio=ratio.target_weights.astype(np.float32),
                local_support_distance=support.target_distance.astype(np.float32),
                ordinary_threshold=ordinary_thresholds.astype(np.float32),
                weighted_threshold=weighted_thresholds.astype(np.float32),
                weighted_kde_p_value=kde_p_values.astype(np.float32),
                weighted_kde_flagged=kde_flagged,
                randomized_uniform=random_uniforms[0].astype(np.float32),
                ordinary_randomized_p_value=ordinary_randomized_p[0].astype(
                    np.float32
                ),
                weighted_randomized_p_value=weighted_randomized_p[0].astype(
                    np.float32
                ),
                ordinary_randomized_flagged=ordinary_randomized_flagged[0],
                weighted_randomized_flagged=weighted_randomized_flagged[0],
                ordinary_review=ordinary_review,
                weighted_review=weighted_review,
                common_resolution_review=common_resolution_review,
                common_local_support_review=common_local_support_review,
                ess_review=ess_review,
                support_review=support_review,
                full_review=full_review,
                matched_random_review=random_review[0],
                matched_score_margin_review=score_margin_review[0],
            )

        shift_result = {
            "shift": shift,
            "image_auroc": float(roc_auc_score(labels, scores)),
            "density_ratio": {
                "domain_auc": ratio.domain_auc,
                "target_reference_count": int(reference_mask.sum()),
                "target_reference_rate": float(reference_mask.mean()),
                "target_reference_anomaly_fraction_diagnostic": (
                    reference_anomaly_fraction
                ),
                "query_count": query_count,
                "source_weight_min": float(ratio.source_weights.min()),
                "source_weight_median": float(np.median(ratio.source_weights)),
                "source_weight_max": float(ratio.source_weights.max()),
                "target_weight_min": float(ratio.target_weights.min()),
                "target_weight_median": float(np.median(ratio.target_weights)),
                "target_weight_max": float(ratio.target_weights.max()),
                "calibration_ess": ess,
                "calibration_ess_ratio": ess_ratio,
            },
            "support": {
                "distance_threshold": support.threshold,
                "unsupported_count": int(support_review.sum()),
                "unsupported_rate": float(support_review.mean()),
                "global_ess_failure": bool(global_ess_failure),
                "infinite_weighted_threshold_count": int(weighted_review.sum()),
            },
            "review_reason_breakdown": review_reason_breakdown(
                labels,
                common_resolution_review,
                ess_review,
                support_review,
                full_review=full_review,
            ),
            "weighted_kde": {
                "bandwidth": kde_bandwidth,
                "finite_sample_conformal_validity": False,
            },
            "randomized_conformal_monte_carlo": {
                "repeats": args.randomization_repeats,
                "seed_sequence": [args.seed, shift],
                "ordinary": randomized_decision_summary(
                    labels,
                    ordinary_randomized_flagged,
                ),
                "weighted": randomized_decision_summary(
                    labels,
                    weighted_randomized_flagged,
                ),
                "ordinary_matched_ess_support": randomized_decision_summary(
                    labels,
                    ordinary_randomized_flagged,
                    randomized_ess_support_review,
                ),
                "weighted_matched_ess_support": randomized_decision_summary(
                    labels,
                    weighted_randomized_flagged,
                    randomized_ess_support_review,
                ),
                "weighted_matched_ess_only": randomized_decision_summary(
                    labels,
                    weighted_randomized_flagged,
                    ess_review,
                ),
                "weighted_matched_support_only": randomized_decision_summary(
                    labels,
                    weighted_randomized_flagged,
                    support_review,
                ),
                "weighted_matched_random_review": randomized_decision_summary(
                    labels,
                    weighted_randomized_flagged,
                    random_review,
                ),
                "weighted_matched_score_margin_review": (
                    randomized_decision_summary(
                        labels,
                        weighted_randomized_flagged,
                        score_margin_review,
                    )
                ),
            },
            "ordinary_conformal": operational_metrics(
                labels,
                scores,
                ordinary_thresholds,
                ordinary_review,
                args.alpha,
            ),
            "weighted_conformal": operational_metrics(
                labels,
                scores,
                weighted_thresholds,
                weighted_review,
                args.alpha,
            ),
            "ordinary_conformal_matched_resolution": operational_metrics(
                labels,
                scores,
                ordinary_thresholds,
                common_resolution_review,
                args.alpha,
            ),
            "weighted_conformal_matched_resolution": operational_metrics(
                labels,
                scores,
                weighted_thresholds,
                common_resolution_review,
                args.alpha,
            ),
            "ordinary_conformal_matched_local_support": operational_metrics(
                labels,
                scores,
                ordinary_thresholds,
                common_local_support_review,
                args.alpha,
            ),
            "weighted_conformal_matched_local_support": operational_metrics(
                labels,
                scores,
                weighted_thresholds,
                common_local_support_review,
                args.alpha,
            ),
            "weighted_kde_surrogate": operational_metrics_from_flags(
                labels,
                kde_flagged,
                np.zeros(len(labels), dtype=bool),
                args.alpha,
            ),
            "ordinary_conformal_randomized": operational_metrics_from_flags(
                labels,
                ordinary_randomized_flagged[0],
                np.zeros(len(labels), dtype=bool),
                args.alpha,
            ),
            "weighted_conformal_randomized": operational_metrics_from_flags(
                labels,
                weighted_randomized_flagged[0],
                np.zeros(len(labels), dtype=bool),
                args.alpha,
            ),
            "ordinary_conformal_randomized_matched_ess_support": (
                operational_metrics_from_flags(
                    labels,
                    ordinary_randomized_flagged[0],
                    randomized_ess_support_review,
                    args.alpha,
                )
            ),
            "weighted_conformal_randomized_matched_ess_support": (
                operational_metrics_from_flags(
                    labels,
                    weighted_randomized_flagged[0],
                    randomized_ess_support_review,
                    args.alpha,
                )
            ),
            "weighted_conformal_ess_support_gate": operational_metrics(
                labels,
                scores,
                weighted_thresholds,
                full_review,
                args.alpha,
            ),
            "decisions_file": str(decision_path),
        }
        payload["shifts"].append(shift_result)
        atomic_json(output_path, payload)

    payload["status"] = "complete"
    atomic_json(output_path, payload)
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
