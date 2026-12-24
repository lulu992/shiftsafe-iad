#!/usr/bin/env python3
"""Aggregate repeated detector and calibration runs with paired uncertainty."""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean, stdev
from typing import Any

import numpy as np


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--detector", action="append", type=Path, default=[])
    parser.add_argument("--calibration", action="append", type=Path, default=[])
    parser.add_argument("--bootstrap-repeats", type=int, default=10_000)
    parser.add_argument("--bootstrap-seed", type=int, default=20_260_719)
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def load_complete(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("status") != "complete":
        raise ValueError(f"Incomplete artifact: {path}")
    return payload


def detector_name(run_id: str) -> str:
    if run_id.startswith("patchcore-"):
        return "PatchCore"
    if run_id.startswith("efficientad-"):
        return "EfficientAD-S"
    raise ValueError(f"Cannot infer detector from run_id: {run_id}")


def category_from_run_id(run_id: str) -> str:
    for category in ("metal_parts", "piled_bags", "pcb"):
        if category in run_id:
            return category
    raise ValueError(f"Cannot infer category from run_id: {run_id}")


def scalar_summary(
    values: list[float],
    rng: np.random.Generator,
    repeats: int,
) -> dict[str, Any]:
    array = np.asarray(values, dtype=np.float64)
    if not len(array):
        raise ValueError("Cannot summarize an empty collection.")
    bootstrap = array[rng.integers(0, len(array), size=(repeats, len(array)))].mean(
        axis=1
    )
    return {
        "n": int(len(array)),
        "mean": float(array.mean()),
        "sample_std": float(stdev(values)) if len(values) > 1 else None,
        "bootstrap_ci95": [
            float(np.quantile(bootstrap, 0.025)),
            float(np.quantile(bootstrap, 0.975)),
        ],
    }


def detector_run(path: Path) -> dict[str, Any]:
    payload = load_complete(path)
    run_id = str(payload["run_id"])
    results = {int(item["shift"]): item for item in payload["results"]}
    if 0 not in results:
        raise ValueError(f"Source shift 0 is absent: {path}")
    source = float(results[0]["metrics"][0]["image_AUROC"])
    target_by_shift = {
        shift: float(item["metrics"][0]["image_AUROC"])
        for shift, item in results.items()
        if shift != 0
    }
    target_values = list(target_by_shift.values())
    return {
        "path": str(path),
        "run_id": run_id,
        "detector": detector_name(run_id),
        "category": str(payload.get("category") or category_from_run_id(run_id)),
        "seed": int(payload["seed"]),
        "source_image_auroc": source,
        "target_by_shift": target_by_shift,
        "target_mean_image_auroc": mean(target_values),
        "target_worst_image_auroc": min(target_values),
        "robustad_ard": mean(min(0.0, value - source) for value in target_values),
        "training_seconds": payload.get("training_seconds"),
        "peak_memory_mib": payload.get("peak_memory_mib"),
    }


def detector_groups(
    runs: list[dict[str, Any]],
    rng: np.random.Generator,
    repeats: int,
) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for run in runs:
        grouped[(run["detector"], run["category"])].append(run)

    output = []
    for (detector, category), group in sorted(grouped.items()):
        output.append(
            {
                "detector": detector,
                "category": category,
                "seeds": sorted(int(run["seed"]) for run in group),
                "source_image_auroc": scalar_summary(
                    [float(run["source_image_auroc"]) for run in group],
                    rng,
                    repeats,
                ),
                "target_mean_image_auroc": scalar_summary(
                    [float(run["target_mean_image_auroc"]) for run in group],
                    rng,
                    repeats,
                ),
                "robustad_ard": scalar_summary(
                    [float(run["robustad_ard"]) for run in group],
                    rng,
                    repeats,
                ),
            }
        )
    return output


def paired_detector_comparisons(
    runs: list[dict[str, Any]],
    rng: np.random.Generator,
    repeats: int,
) -> list[dict[str, Any]]:
    indexed = {
        (run["detector"], run["category"], run["seed"]): run for run in runs
    }
    output = []
    for category in ("metal_parts", "pcb", "piled_bags"):
        seeds = sorted(
            {
                int(seed)
                for detector, item_category, seed in indexed
                if detector == "EfficientAD-S"
                and item_category == category
                and ("PatchCore", category, seed) in indexed
            }
        )
        if not seeds:
            continue
        target_delta = [
            float(indexed[("PatchCore", category, seed)]["target_mean_image_auroc"])
            - float(
                indexed[("EfficientAD-S", category, seed)][
                    "target_mean_image_auroc"
                ]
            )
            for seed in seeds
        ]
        ard_delta = [
            float(indexed[("PatchCore", category, seed)]["robustad_ard"])
            - float(indexed[("EfficientAD-S", category, seed)]["robustad_ard"])
            for seed in seeds
        ]
        output.append(
            {
                "comparison": "PatchCore_minus_EfficientAD-S",
                "category": category,
                "paired_seeds": seeds,
                "target_mean_image_auroc_delta": scalar_summary(
                    target_delta,
                    rng,
                    repeats,
                ),
                "robustad_ard_delta": scalar_summary(ard_delta, rng, repeats),
            }
        )
    return output


def calibration_shift_rows(path: Path) -> list[dict[str, Any]]:
    payload = load_complete(path)
    run_id = str(payload["run_id"])
    rows = []
    for shift in payload["shifts"]:
        if int(shift["shift"]) == 0:
            continue
        ordinary = shift["ordinary_conformal_matched_resolution"]
        weighted = shift["weighted_conformal_matched_resolution"]
        row: dict[str, Any] = {
            "path": str(path),
            "run_id": run_id,
            "detector": detector_name(run_id),
            "category": category_from_run_id(run_id),
            "seed": int(payload.get("randomized_conformal", {}).get("base_seed") or 0),
            "shift": int(shift["shift"]),
            "target_pool_mode": str(payload["target_pool_mode"]),
            "automatic_coverage": float(ordinary["automatic_coverage"]),
            "ordinary_far": float(ordinary["false_alarm_rate_total_normal"]),
            "weighted_far": float(weighted["false_alarm_rate_total_normal"]),
            "ordinary_miss": float(ordinary["miss_rate_total_anomalous"]),
            "weighted_miss": float(weighted["miss_rate_total_anomalous"]),
            "far_delta": float(weighted["false_alarm_rate_total_normal"])
            - float(ordinary["false_alarm_rate_total_normal"]),
            "miss_delta": float(weighted["miss_rate_total_anomalous"])
            - float(ordinary["miss_rate_total_anomalous"]),
            "calibration_ess_ratio": float(
                shift["density_ratio"]["calibration_ess_ratio"]
            ),
            "unsupported_rate": float(shift["support"]["unsupported_rate"]),
        }
        randomization = shift.get("randomized_conformal_monte_carlo")
        if randomization:
            weighted_gate = randomization.get("weighted_matched_ess_support")
            ordinary_gate = randomization.get("ordinary_matched_ess_support")
            row.update(
                randomized_ordinary_far=float(
                    randomization["ordinary"][
                        "false_alarm_rate_total_normal"
                    ]["mean"]
                ),
                randomized_weighted_far=float(
                    randomization["weighted"][
                        "false_alarm_rate_total_normal"
                    ]["mean"]
                ),
                randomized_ordinary_miss=float(
                    randomization["ordinary"]["miss_rate_total_anomalous"][
                        "mean"
                    ]
                ),
                randomized_weighted_miss=float(
                    randomization["weighted"]["miss_rate_total_anomalous"][
                        "mean"
                    ]
                ),
                randomized_gate_coverage=float(
                    weighted_gate["automatic_coverage"]
                    if weighted_gate
                    else shift[
                        "weighted_conformal_randomized_matched_ess_support"
                    ]["automatic_coverage"]
                ),
            )
            if weighted_gate and ordinary_gate:
                row.update(
                    randomized_gated_ordinary_far=float(
                        ordinary_gate["false_alarm_rate_total_normal"]["mean"]
                    ),
                    randomized_gated_weighted_far=float(
                        weighted_gate["false_alarm_rate_total_normal"]["mean"]
                    ),
                    randomized_gated_ordinary_miss=float(
                        ordinary_gate["miss_rate_total_anomalous"]["mean"]
                    ),
                    randomized_gated_weighted_miss=float(
                        weighted_gate["miss_rate_total_anomalous"]["mean"]
                    ),
                )
        rows.append(row)
    return rows


def seed_from_run_id(run_id: str) -> int:
    marker = "-seed"
    if marker not in run_id:
        raise ValueError(f"Seed is absent from run_id: {run_id}")
    suffix = run_id.split(marker, maxsplit=1)[1]
    return int(suffix.split("-", maxsplit=1)[0])


def hierarchical_summary(
    rows: list[dict[str, Any]],
    metric: str,
    rng: np.random.Generator,
    repeats: int,
) -> dict[str, Any]:
    by_seed: dict[int, list[float]] = defaultdict(list)
    for row in rows:
        by_seed[int(row["seed"])].append(float(row[metric]))
    seeds = sorted(by_seed)
    observed_seed_means = [mean(by_seed[seed]) for seed in seeds]
    bootstrap = np.empty(repeats, dtype=np.float64)
    for index in range(repeats):
        sampled_seed_indices = rng.integers(0, len(seeds), size=len(seeds))
        sampled_seed_means = []
        for seed_index in sampled_seed_indices:
            values = np.asarray(by_seed[seeds[int(seed_index)]], dtype=np.float64)
            sampled = values[rng.integers(0, len(values), size=len(values))]
            sampled_seed_means.append(float(sampled.mean()))
        bootstrap[index] = mean(sampled_seed_means)
    return {
        "seed_count": len(seeds),
        "shift_count": len(rows),
        "mean": mean(observed_seed_means),
        "seed_level_sample_std": (
            stdev(observed_seed_means) if len(observed_seed_means) > 1 else None
        ),
        "hierarchical_bootstrap_ci95": [
            float(np.quantile(bootstrap, 0.025)),
            float(np.quantile(bootstrap, 0.975)),
        ],
    }


def calibration_groups(
    rows: list[dict[str, Any]],
    rng: np.random.Generator,
    repeats: int,
) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[
            (row["detector"], row["category"], row["target_pool_mode"])
        ].append(row)
    output = []
    for (detector, category, mode), group in sorted(grouped.items()):
        metrics = (
            "automatic_coverage",
            "ordinary_far",
            "weighted_far",
            "far_delta",
            "ordinary_miss",
            "weighted_miss",
            "miss_delta",
            "calibration_ess_ratio",
            "unsupported_rate",
        )
        item: dict[str, Any] = {
            "detector": detector,
            "category": category,
            "target_pool_mode": mode,
            "seeds": sorted({int(row["seed"]) for row in group}),
            "metrics": {
                metric: hierarchical_summary(group, metric, rng, repeats)
                for metric in metrics
            },
        }
        if all("randomized_ordinary_far" in row for row in group):
            randomized_metrics = (
                "randomized_ordinary_far",
                "randomized_weighted_far",
                "randomized_ordinary_miss",
                "randomized_weighted_miss",
                "randomized_gate_coverage",
            )
            item["randomized_metrics"] = {
                metric: hierarchical_summary(group, metric, rng, repeats)
                for metric in randomized_metrics
            }
            gated_metrics = (
                "randomized_gated_ordinary_far",
                "randomized_gated_weighted_far",
                "randomized_gated_ordinary_miss",
                "randomized_gated_weighted_miss",
            )
            if all(metric in row for row in group for metric in gated_metrics):
                item["randomized_gated_metrics"] = {
                    metric: hierarchical_summary(group, metric, rng, repeats)
                    for metric in gated_metrics
                }
        output.append(item)
    return output


def main() -> int:
    args = parse_args()
    if args.bootstrap_repeats <= 0:
        raise SystemExit("--bootstrap-repeats must be positive.")
    rng = np.random.default_rng(args.bootstrap_seed)
    detector_runs = [detector_run(path) for path in args.detector]
    calibration_rows = [
        row
        for path in args.calibration
        for row in calibration_shift_rows(path)
    ]
    for row in calibration_rows:
        if row["seed"] == 0:
            row["seed"] = seed_from_run_id(str(row["run_id"]))

    payload = {
        "artifact_type": "repeated_experiment_analysis",
        "bootstrap": {
            "repeats": args.bootstrap_repeats,
            "seed": args.bootstrap_seed,
            "detector_resampling_unit": "seed",
            "calibration_resampling_units": ["seed", "shift_within_seed"],
        },
        "detector_runs": detector_runs,
        "detector_groups": detector_groups(
            detector_runs,
            rng,
            args.bootstrap_repeats,
        ),
        "paired_detector_comparisons": paired_detector_comparisons(
            detector_runs,
            rng,
            args.bootstrap_repeats,
        ),
        "calibration_groups": calibration_groups(
            calibration_rows,
            rng,
            args.bootstrap_repeats,
        ),
        "interpretation_note": (
            "Intervals over a handful of seeds are descriptive and must not be "
            "promoted to strong significance claims."
        ),
    }
    text = json.dumps(payload, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
