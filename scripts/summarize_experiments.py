#!/usr/bin/env python3
"""Create compact detector and matched-calibration summaries from run JSON."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--detector", action="append", type=Path, default=[])
    parser.add_argument("--calibration", action="append", type=Path, default=[])
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def load_complete(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("status") != "complete":
        raise ValueError(f"Incomplete artifact: {path}")
    return payload


def average(values: list[float | None]) -> float | None:
    finite = [float(value) for value in values if value is not None]
    return mean(finite) if finite else None


def detector_summary(path: Path) -> dict[str, Any]:
    payload = load_complete(path)
    by_shift = {int(item["shift"]): item for item in payload["results"]}
    if 0 not in by_shift:
        raise ValueError(f"Source shift 0 is missing: {path}")
    source = float(by_shift[0]["metrics"][0]["image_AUROC"])
    target = [
        float(by_shift[shift]["metrics"][0]["image_AUROC"])
        for shift in sorted(by_shift)
        if shift != 0
    ]
    if not target:
        raise ValueError(f"No target shifts found: {path}")
    return {
        "path": str(path),
        "run_id": payload["run_id"],
        "category": payload["category"],
        "seed": int(payload["seed"]),
        "source_image_auroc": source,
        "target_mean_image_auroc": mean(target),
        "target_worst_image_auroc": min(target),
        "robustad_ard": mean(min(0.0, value - source) for value in target),
        "elapsed_seconds": payload.get("elapsed_seconds"),
        "training_seconds": payload.get("training_seconds"),
        "quantile_seconds": payload.get("quantile_seconds"),
        "peak_memory_mib": payload.get("peak_memory_mib"),
        "reported_metric_score_space": payload.get(
            "reported_metric_score_space"
        ),
    }


def method_summary(shifts: list[dict[str, Any]], method: str) -> dict[str, Any]:
    rows = [item[method] for item in shifts]
    return {
        "automatic_coverage": average(
            [row.get("automatic_coverage") for row in rows]
        ),
        "review_rate": average([row.get("review_rate") for row in rows]),
        "false_alarm_rate_total_normal": average(
            [row.get("false_alarm_rate_total_normal") for row in rows]
        ),
        "miss_rate_total_anomalous": average(
            [row.get("miss_rate_total_anomalous") for row in rows]
        ),
        "coverage_gap_review_as_safe": average(
            [row.get("coverage_gap_review_as_safe") for row in rows]
        ),
    }


def calibration_summary(path: Path) -> dict[str, Any]:
    payload = load_complete(path)
    target_shifts = [
        item for item in payload["shifts"] if int(item["shift"]) != 0
    ]
    if not target_shifts:
        raise ValueError(f"No target shifts found: {path}")
    ordinary = method_summary(
        target_shifts,
        "ordinary_conformal_matched_resolution",
    )
    weighted = method_summary(
        target_shifts,
        "weighted_conformal_matched_resolution",
    )
    summary = {
        "path": str(path),
        "run_id": payload["run_id"],
        "target_pool_mode": payload["target_pool_mode"],
        "target_shift_count": len(target_shifts),
        "ordinary_matched_resolution": ordinary,
        "weighted_matched_resolution": weighted,
        "weighted_minus_ordinary": {
            "false_alarm_rate_total_normal": (
                weighted["false_alarm_rate_total_normal"]
                - ordinary["false_alarm_rate_total_normal"]
            ),
            "miss_rate_total_anomalous": (
                weighted["miss_rate_total_anomalous"]
                - ordinary["miss_rate_total_anomalous"]
            ),
        },
    }
    if all("randomized_conformal_monte_carlo" in item for item in target_shifts):
        randomized: dict[str, Any] = {}
        for method in ("ordinary", "weighted"):
            randomized[method] = {
                metric: average(
                    [
                        item["randomized_conformal_monte_carlo"][method][metric][
                            "mean"
                        ]
                        for item in target_shifts
                    ]
                )
                for metric in (
                    "flag_rate",
                    "false_alarm_rate_total_normal",
                    "miss_rate_total_anomalous",
                )
            }
        randomized["weighted_minus_ordinary"] = {
            metric: randomized["weighted"][metric]
            - randomized["ordinary"][metric]
            for metric in (
                "false_alarm_rate_total_normal",
                "miss_rate_total_anomalous",
            )
        }
        randomized["matched_ess_support_automatic_coverage"] = average(
            [
                item["randomized_conformal_monte_carlo"].get(
                    "weighted_matched_ess_support",
                    item["weighted_conformal_randomized_matched_ess_support"],
                )["automatic_coverage"]
                for item in target_shifts
            ]
        )
        summary["randomized_conformal_monte_carlo"] = randomized
    return summary


def main() -> int:
    args = parse_args()
    payload = {
        "artifact_type": "compact_experiment_summary",
        "detectors": [detector_summary(path) for path in args.detector],
        "calibration": [
            calibration_summary(path) for path in args.calibration
        ],
    }
    text = json.dumps(payload, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
