#!/usr/bin/env python3
"""Sweep the global ESS-ratio gate threshold from stored primary calibration runs.

The global ESS gate is a per-shift decision: every query of a target shift is
reviewed when the calibration ESS ratio falls below the threshold. Each primary
result stores that ratio together with the resolution/support-only decisions, so
the compound routes can be rebuilt exactly for any threshold without rerunning
the detector:

* deterministic route: resolution OR support OR ESS
  -> ``weighted_conformal_matched_local_support`` when the shift passes ESS;
* randomized route: support OR ESS
  -> ``randomized:weighted_matched_support_only`` when the shift passes ESS.

At the primary threshold the rebuilt rows are checked against the stored
``weighted_conformal_ess_support_gate`` and
``randomized:weighted_matched_ess_support`` rows.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
from statistics import mean, median, stdev
from typing import Any


PRIMARY_THRESHOLD = 0.30
DEFAULT_THRESHOLDS = (0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50)
ROUTES = ("deterministic", "randomized")
METRICS = (
    "automatic_coverage",
    "false_alarm_rate_total_normal",
    "miss_rate_total_anomalous",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", action="append", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-markdown", type=Path, required=True)
    parser.add_argument(
        "--thresholds", nargs="+", type=float, default=list(DEFAULT_THRESHOLDS)
    )
    return parser.parse_args()


def detector_name(run_id: str) -> str:
    if run_id.startswith("patchcore-"):
        return "PatchCore"
    if run_id.startswith("efficientad-"):
        return "EfficientAD-S"
    raise ValueError(f"Cannot infer detector from run_id: {run_id}")


def category_name(run_id: str) -> str:
    for category in ("metal_parts", "pcb", "piled_bags", "aebad_s"):
        if category in run_id:
            return category
    raise ValueError(f"Cannot infer category from run_id: {run_id}")


def find_primary_results(roots: list[Path]) -> list[Path]:
    paths = {
        path.resolve()
        for root in roots
        for path in root.rglob("result.json")
        if path.parent.name == "mixed" and path.parent.parent.name == "shiftsafe"
    }
    if not paths:
        raise FileNotFoundError("No primary shiftsafe/mixed/result.json files found.")
    return sorted(paths)


def validate_primary(payload: dict[str, Any], path: Path) -> None:
    expected = {
        "status": "complete",
        "target_pool_mode": "mixed",
        "alpha": 0.05,
        "min_ess_ratio": PRIMARY_THRESHOLD,
        "weight_clip": [0.05, 20.0],
    }
    for key, value in expected.items():
        if payload.get(key) != value:
            raise ValueError(
                f"Primary-run contract mismatch for {key} in {path}: "
                f"{payload.get(key)!r} != {value!r}"
            )
    if payload.get("analysis_tag") not in (None, ""):
        raise ValueError(f"Sensitivity result supplied as a primary run: {path}")


def counts(shift: dict[str, Any]) -> tuple[int, int, int]:
    item = shift["weighted_conformal_matched_local_support"]
    return (
        int(item["num_images"]),
        int(item["normal_images"]),
        int(item["anomalous_images"]),
    )


def route_row(shift: dict[str, Any], route: str, passes_ess: bool) -> dict[str, float]:
    """Operational rates and pooled numerators of one route on one shift."""
    num_images, normal_images, anomalous_images = counts(shift)
    if not passes_ess:
        return {
            "automatic_coverage": 0.0,
            "false_alarm_rate_total_normal": 0.0,
            "miss_rate_total_anomalous": 0.0,
            "automatic_count": 0.0,
            "false_alarm_count": 0.0,
            "miss_count": 0.0,
        }
    if route == "deterministic":
        item = shift["weighted_conformal_matched_local_support"]
        return {
            "automatic_coverage": float(item["automatic_coverage"]),
            "false_alarm_rate_total_normal": float(item["false_alarm_rate_total_normal"]),
            "miss_rate_total_anomalous": float(item["miss_rate_total_anomalous"]),
            "automatic_count": float(num_images - int(item["review_count"])),
            "false_alarm_count": float(item["false_alarm_count"]),
            "miss_count": float(item["miss_count"]),
        }
    item = shift["randomized_conformal_monte_carlo"]["weighted_matched_support_only"]
    far = float(item["false_alarm_rate_total_normal"]["mean"])
    miss = float(item["miss_rate_total_anomalous"]["mean"])
    coverage = float(item["automatic_coverage"])
    return {
        "automatic_coverage": coverage,
        "false_alarm_rate_total_normal": far,
        "miss_rate_total_anomalous": miss,
        "automatic_count": coverage * num_images,
        "false_alarm_count": far * normal_images,
        "miss_count": miss * anomalous_images,
    }


def check_primary_reconstruction(shift: dict[str, Any], path: Path) -> None:
    passes = float(shift["density_ratio"]["calibration_ess_ratio"]) >= PRIMARY_THRESHOLD
    stored = {
        "deterministic": {
            metric: float(shift["weighted_conformal_ess_support_gate"][metric])
            for metric in METRICS
        },
        "randomized": {
            "automatic_coverage": float(
                shift["randomized_conformal_monte_carlo"]["weighted_matched_ess_support"][
                    "automatic_coverage"
                ]
            ),
            "false_alarm_rate_total_normal": float(
                shift["randomized_conformal_monte_carlo"]["weighted_matched_ess_support"][
                    "false_alarm_rate_total_normal"
                ]["mean"]
            ),
            "miss_rate_total_anomalous": float(
                shift["randomized_conformal_monte_carlo"]["weighted_matched_ess_support"][
                    "miss_rate_total_anomalous"
                ]["mean"]
            ),
        },
    }
    if bool(shift["support"]["global_ess_failure"]) == passes:
        raise ValueError(f"Stored ESS flag disagrees with stored ratio in {path}")
    for route in ROUTES:
        rebuilt = route_row(shift, route, passes)
        for metric in METRICS:
            if not math.isclose(rebuilt[metric], stored[route][metric], abs_tol=1e-12):
                raise ValueError(
                    f"Reconstruction mismatch ({route}, {metric}, shift "
                    f"{shift['shift']}) in {path}: {rebuilt[metric]} != "
                    f"{stored[route][metric]}"
                )


def scalar_summary(values: list[float]) -> dict[str, float | int | None]:
    return {
        "n_seeds": len(values),
        "mean": mean(values),
        "sample_std": stdev(values) if len(values) > 1 else None,
        "min": min(values),
        "max": max(values),
    }


def summarize(rows: list[dict[str, Any]], thresholds: list[float]) -> dict[str, Any]:
    grouped: dict[tuple[str, str, str, float], list[dict[str, Any]]] = defaultdict(list)
    pooled: dict[tuple[str, float], dict[str, float]] = defaultdict(
        lambda: defaultdict(float)
    )
    for row in rows:
        grouped[(row["detector"], row["category"], row["route"], row["threshold"])].append(row)
        total = pooled[(row["route"], row["threshold"])]
        for key in (
            "automatic_count",
            "false_alarm_count",
            "miss_count",
            "num_images",
            "normal_images",
            "anomalous_images",
        ):
            total[key] += row[key]
        total["shifts"] += 1
        total["shifts_passing_ess"] += int(row["passes_ess"])

    groups = []
    for (detector, category, route, threshold), group in sorted(grouped.items()):
        by_seed: dict[int, list[dict[str, Any]]] = defaultdict(list)
        for row in group:
            by_seed[int(row["seed"])].append(row)
        per_seed = [
            {
                "seed": seed,
                "target_shift_count": len(seed_rows),
                "shifts_passing_ess": sum(int(row["passes_ess"]) for row in seed_rows),
                **{
                    metric: mean(float(row[metric]) for row in seed_rows)
                    for metric in METRICS
                },
            }
            for seed, seed_rows in sorted(by_seed.items())
        ]
        groups.append(
            {
                "detector": detector,
                "category": category,
                "route": route,
                "threshold": threshold,
                "seeds": [item["seed"] for item in per_seed],
                "shifts_passing_ess": sum(item["shifts_passing_ess"] for item in per_seed),
                "target_shift_runs": sum(item["target_shift_count"] for item in per_seed),
                "per_seed_macro_over_target_shifts": per_seed,
                "metrics": {
                    metric: scalar_summary([float(item[metric]) for item in per_seed])
                    for metric in METRICS
                },
            }
        )

    pooled_rows = []
    for route in ROUTES:
        for threshold in thresholds:
            total = pooled[(route, threshold)]
            pooled_rows.append(
                {
                    "route": route,
                    "threshold": threshold,
                    "target_images": int(total["num_images"]),
                    "automatic_decisions": total["automatic_count"],
                    "automatic_coverage": total["automatic_count"] / total["num_images"],
                    "false_alarm_rate_total_normal": total["false_alarm_count"]
                    / total["normal_images"],
                    "miss_rate_total_anomalous": total["miss_count"]
                    / total["anomalous_images"],
                    "shifts_passing_ess": int(total["shifts_passing_ess"]),
                    "target_shift_runs": int(total["shifts"]),
                }
            )
    return {"groups": groups, "pooled": pooled_rows}


def ess_ratio_distribution(ratios: dict[tuple[str, str], list[float]]) -> list[dict[str, Any]]:
    return [
        {
            "detector": detector,
            "category": category,
            "target_shift_runs": len(values),
            "min": min(values),
            "median": median(values),
            "max": max(values),
            "fraction_at_or_above_primary": sum(v >= PRIMARY_THRESHOLD for v in values)
            / len(values),
        }
        for (detector, category), values in sorted(ratios.items())
    ]


def pct(value: float) -> str:
    return f"{100.0 * value:.2f}"


def markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# Global ESS-Ratio Threshold Sweep",
        "",
        f"Rebuilt exactly from stored primary mixed-pool results "
        f"({payload['result_file_count']} runs). The "
        f"primary threshold is {PRIMARY_THRESHOLD:.2f}; at that value every rebuilt "
        "shift row matches the stored compound-gate row. All other gates "
        "(alpha = 0.05, weight clip [0.05, 20], k = 5, 0.95 support quantile, "
        "32 PCA components) are unchanged. Values are percentages.",
        "",
        "## Calibration ESS ratio by detector and category",
        "",
        "| Detector | Category | Shift-runs | Min | Median | Max | >= 0.30 |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for item in payload["ess_ratio_distribution"]:
        lines.append(
            f"| {item['detector']} | {item['category']} | {item['target_shift_runs']} | "
            f"{item['min']:.3f} | {item['median']:.3f} | {item['max']:.3f} | "
            f"{pct(item['fraction_at_or_above_primary'])} |"
        )
    for route in ROUTES:
        lines.extend(
            [
                "",
                f"## Pooled {route} route (all {payload['result_file_count']} runs, "
                "target shifts only)",
                "",
                "| ESS threshold | Shifts passing ESS | Automatic decisions | "
                "Auto coverage | Population FAR | Defect escape |",
                "|---:|---:|---:|---:|---:|---:|",
            ]
        )
        for item in payload["pooled"]:
            if item["route"] != route:
                continue
            lines.append(
                f"| {item['threshold']:.2f} | {item['shifts_passing_ess']}/"
                f"{item['target_shift_runs']} | {item['automatic_decisions']:.1f} / "
                f"{item['target_images']} | {pct(item['automatic_coverage'])} | "
                f"{pct(item['false_alarm_rate_total_normal'])} | "
                f"{pct(item['miss_rate_total_anomalous'])} |"
            )
    lines.extend(
        [
            "",
            "Zero false alarms and zero escape at zero automatic coverage denote "
            "full review, not a zero-error automatic system.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    thresholds = sorted(set(args.thresholds) | {PRIMARY_THRESHOLD})
    rows: list[dict[str, Any]] = []
    ratios: dict[tuple[str, str], list[float]] = defaultdict(list)
    seen: set[tuple[str, int]] = set()
    result_paths = find_primary_results(args.root)
    for path in result_paths:
        payload = json.loads(path.read_text(encoding="utf-8"))
        validate_primary(payload, path)
        run_id = str(payload["run_id"])
        detector = detector_name(run_id)
        category = category_name(run_id)
        seed = int(payload["randomized_conformal"]["base_seed"])
        for shift in payload["shifts"]:
            shift_id = int(shift["shift"])
            if shift_id == 0:
                continue
            if (run_id, shift_id) in seen:
                raise ValueError(f"Duplicate shift row: {(run_id, shift_id)}")
            seen.add((run_id, shift_id))
            check_primary_reconstruction(shift, path)
            ess_ratio = float(shift["density_ratio"]["calibration_ess_ratio"])
            ratios[(detector, category)].append(ess_ratio)
            num_images, normal_images, anomalous_images = counts(shift)
            for threshold in thresholds:
                passes = ess_ratio >= threshold
                for route in ROUTES:
                    rows.append(
                        {
                            "run_id": run_id,
                            "detector": detector,
                            "category": category,
                            "seed": seed,
                            "shift": shift_id,
                            "route": route,
                            "threshold": threshold,
                            "ess_ratio": ess_ratio,
                            "passes_ess": passes,
                            "num_images": num_images,
                            "normal_images": normal_images,
                            "anomalous_images": anomalous_images,
                            **route_row(shift, route, passes),
                        }
                    )

    payload = {
        "artifact_type": "ess_threshold_sweep",
        "primary_threshold": PRIMARY_THRESHOLD,
        "thresholds": thresholds,
        "result_file_count": len(result_paths),
        "target_shift_run_count": len(seen),
        "primary_reconstruction_check": "passed",
        "ess_ratio_distribution": ess_ratio_distribution(ratios),
        **summarize(rows, thresholds),
    }
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    args.output_markdown.write_text(markdown(payload), encoding="utf-8")
    print(f"Wrote {args.output_json} and {args.output_markdown}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
