#!/usr/bin/env python3
"""Validate and summarize the predeclared calibration sensitivity grid."""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean, stdev
from typing import Any


ALPHA_TAGS = {
    "alpha001": 0.01,
    "alpha0025": 0.025,
    "alpha005": 0.05,
    "alpha010": 0.10,
    "alpha020": 0.20,
}
CLIP_TAGS = {
    "clipmax5": 5.0,
    "clipmax10": 10.0,
    "clipmax20": 20.0,
    "clipmax50": 50.0,
}
EXPECTED_METHODS = {
    "ordinary_conformal_matched_resolution",
    "weighted_conformal_matched_resolution",
    "weighted_conformal_ess_support_gate",
    "weighted_kde_surrogate",
    "ordinary_conformal_randomized_monte_carlo",
    "weighted_conformal_randomized_monte_carlo",
    "weighted_randomized_matched_ess_support",
}
METRICS = (
    "automatic_coverage",
    "review_rate",
    "false_alarm_rate_total_normal",
    "miss_rate_total_anomalous",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--risk-coverage", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def close(actual: float, expected: float) -> bool:
    return abs(actual - expected) <= 1e-12


def load_rows(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("artifact_type") != "risk_coverage_rows":
        raise ValueError(f"Not a risk-coverage artifact: {path}")
    return [dict(row) for row in payload["rows"]]


def sensitivity_coordinate(row: dict[str, Any]) -> tuple[str, float]:
    tag = str(row["analysis_tag"])
    alpha = float(row["alpha"])
    clip_min = float(row["weight_clip_min"])
    clip_max = float(row["weight_clip_max"])
    if not close(clip_min, 0.05):
        raise ValueError(f"Unexpected clip minimum for {tag}: {clip_min}")
    if tag in ALPHA_TAGS:
        expected = ALPHA_TAGS[tag]
        if not close(alpha, expected) or not close(clip_max, 20.0):
            raise ValueError(
                f"Alpha-grid contract mismatch for {tag}: "
                f"alpha={alpha}, clip_max={clip_max}"
            )
        return "alpha", expected
    if tag in CLIP_TAGS:
        expected = CLIP_TAGS[tag]
        if not close(alpha, 0.05) or not close(clip_max, expected):
            raise ValueError(
                f"Clip-grid contract mismatch for {tag}: "
                f"alpha={alpha}, clip_max={clip_max}"
            )
        return "weight_clip_max", expected
    raise ValueError(f"Unexpected sensitivity tag: {tag}")


def validate_completeness(rows: list[dict[str, Any]]) -> dict[str, Any]:
    expected_tags = set(ALPHA_TAGS) | set(CLIP_TAGS)
    by_run_tag: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    run_tags: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        if row.get("analysis_tag") is None:
            continue
        if row["target_pool_mode"] != "mixed":
            raise ValueError(
                "Sensitivity analysis must use the mixed target pool: "
                f"{row['path']}"
            )
        tag = str(row["analysis_tag"])
        run_id = str(row["run_id"])
        sensitivity_coordinate(row)
        by_run_tag[(run_id, tag)].append(row)
        run_tags[run_id].add(tag)

    if not run_tags:
        raise ValueError("No tagged sensitivity rows were found.")
    for run_id, tags in sorted(run_tags.items()):
        if tags != expected_tags:
            missing = sorted(expected_tags - tags)
            extra = sorted(tags - expected_tags)
            raise ValueError(
                f"Incomplete sensitivity grid for {run_id}: "
                f"missing={missing}, extra={extra}"
            )
    for key, group in sorted(by_run_tag.items()):
        methods = [str(row["method"]) for row in group]
        if len(methods) != len(set(methods)):
            raise ValueError(f"Duplicate methods for {key}")
        if set(methods) != EXPECTED_METHODS:
            raise ValueError(
                f"Method contract mismatch for {key}: {sorted(methods)}"
            )
    return {
        "run_count": len(run_tags),
        "configuration_count": len(by_run_tag),
        "method_rows": sum(len(group) for group in by_run_tag.values()),
        "tags_per_run": len(expected_tags),
        "methods_per_configuration": len(EXPECTED_METHODS),
        "complete": True,
    }


def summarize_values(values: list[float]) -> dict[str, Any]:
    return {
        "n": len(values),
        "mean": mean(values),
        "sample_std": stdev(values) if len(values) > 1 else None,
        "minimum": min(values),
        "maximum": max(values),
    }


def build_curves(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[
        tuple[str, str, str, str, float], list[dict[str, Any]]
    ] = defaultdict(list)
    for row in rows:
        if row.get("analysis_tag") is None:
            continue
        axis, setting = sensitivity_coordinate(row)
        key = (
            str(row["detector"]),
            str(row["category"]),
            axis,
            str(row["method"]),
            setting,
        )
        grouped[key].append(row)

    curves: dict[tuple[str, str, str, str], list[dict[str, Any]]] = defaultdict(
        list
    )
    for key, group in sorted(grouped.items()):
        detector, category, axis, method, setting = key
        curves[(detector, category, axis, method)].append(
            {
                "setting": setting,
                "seeds": sorted(int(row["seed"]) for row in group),
                "metrics": {
                    metric: summarize_values(
                        [float(row[metric]) for row in group]
                    )
                    for metric in METRICS
                },
            }
        )

    return [
        {
            "detector": detector,
            "category": category,
            "axis": axis,
            "method": method,
            "points": sorted(points, key=lambda point: point["setting"]),
        }
        for (detector, category, axis, method), points in sorted(curves.items())
    ]


def main() -> int:
    args = parse_args()
    rows = load_rows(args.risk_coverage)
    payload = {
        "artifact_type": "calibration_sensitivity_analysis",
        "contract": {
            "target_pool_mode": "mixed",
            "alpha_values": list(ALPHA_TAGS.values()),
            "alpha_axis_fixed_weight_clip": [0.05, 20.0],
            "weight_clip_max_values": list(CLIP_TAGS.values()),
            "weight_clip_axis_fixed_alpha": 0.05,
            "weight_clip_axis_fixed_minimum": 0.05,
            "post_hoc_selection_permitted": False,
        },
        "completeness": validate_completeness(rows),
        "curves": build_curves(rows),
        "interpretation_note": (
            "The fixed grid is a sensitivity analysis, not a source for "
            "post-hoc best-setting claims. Single-seed standard deviations "
            "are intentionally null."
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
