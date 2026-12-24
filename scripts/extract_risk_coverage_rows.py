#!/usr/bin/env python3
"""Extract tidy macro risk-coverage rows from calibration evaluations."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--calibration", action="append", type=Path, default=[])
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def detector_name(run_id: str) -> str:
    if run_id.startswith("patchcore-"):
        return "PatchCore"
    if run_id.startswith("efficientad-"):
        return "EfficientAD-S"
    raise ValueError(f"Cannot infer detector from run_id: {run_id}")


def category_name(run_id: str) -> str:
    for category in ("metal_parts", "piled_bags", "pcb", "aebad_s"):
        if category in run_id:
            return category
    raise ValueError(f"Cannot infer category from run_id: {run_id}")


def seed_value(run_id: str) -> int:
    suffix = run_id.split("-seed", maxsplit=1)[1]
    return int(suffix.split("-", maxsplit=1)[0])


def macro_method(shifts: list[dict[str, Any]], method: str) -> dict[str, float]:
    rows = [shift[method] for shift in shifts]
    return {
        "automatic_coverage": mean(float(row["automatic_coverage"]) for row in rows),
        "review_rate": mean(float(row["review_rate"]) for row in rows),
        "false_alarm_rate_total_normal": mean(
            float(row["false_alarm_rate_total_normal"]) for row in rows
        ),
        "miss_rate_total_anomalous": mean(
            float(row["miss_rate_total_anomalous"]) for row in rows
        ),
    }


def randomized_macro(
    shifts: list[dict[str, Any]],
    method: str,
) -> dict[str, float]:
    if not all(
        method in shift["randomized_conformal_monte_carlo"] for shift in shifts
    ):
        if method == "weighted_matched_ess_support":
            return macro_method(
                shifts,
                "weighted_conformal_randomized_matched_ess_support",
            )
        raise ValueError(f"Randomized method is absent: {method}")
    rows = [shift["randomized_conformal_monte_carlo"][method] for shift in shifts]
    return {
        "automatic_coverage": mean(
            float(row.get("automatic_coverage", 1.0)) for row in rows
        ),
        "review_rate": mean(float(row.get("review_rate", 0.0)) for row in rows),
        "false_alarm_rate_total_normal": mean(
            float(row["false_alarm_rate_total_normal"]["mean"]) for row in rows
        ),
        "miss_rate_total_anomalous": mean(
            float(row["miss_rate_total_anomalous"]["mean"]) for row in rows
        ),
    }


def rows_for(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("status") != "complete":
        raise ValueError(f"Incomplete artifact: {path}")
    run_id = str(payload["run_id"])
    shifts = [shift for shift in payload["shifts"] if int(shift["shift"]) != 0]
    base = {
        "path": str(path),
        "run_id": run_id,
        "detector": detector_name(run_id),
        "category": category_name(run_id),
        "seed": seed_value(run_id),
        "target_pool_mode": payload["target_pool_mode"],
        "alpha": float(payload["alpha"]),
        "weight_clip_min": float(payload["weight_clip"][0]),
        "weight_clip_max": float(payload["weight_clip"][1]),
        "analysis_tag": payload.get("analysis_tag"),
        "target_shift_count": len(shifts),
    }
    methods = (
        "ordinary_conformal_matched_resolution",
        "weighted_conformal_matched_resolution",
        "weighted_conformal_ess_support_gate",
        "weighted_kde_surrogate",
    )
    output = [
        {**base, "method": method, **macro_method(shifts, method)}
        for method in methods
    ]
    if all("randomized_conformal_monte_carlo" in shift for shift in shifts):
        output.extend(
            [
                {
                    **base,
                    "method": "ordinary_conformal_randomized_monte_carlo",
                    **randomized_macro(shifts, "ordinary"),
                },
                {
                    **base,
                    "method": "weighted_conformal_randomized_monte_carlo",
                    **randomized_macro(shifts, "weighted"),
                },
                {
                    **base,
                    "method": "weighted_randomized_matched_ess_support",
                    **randomized_macro(
                        shifts,
                        "weighted_matched_ess_support",
                    ),
                },
            ]
        )
    return output


def main() -> int:
    args = parse_args()
    payload = {
        "artifact_type": "risk_coverage_rows",
        "rows": [row for path in args.calibration for row in rows_for(path)],
    }
    text = json.dumps(payload, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
