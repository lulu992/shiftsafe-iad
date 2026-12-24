#!/usr/bin/env python3
"""Aggregate matched-workload review controls from primary calibration runs."""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean, stdev
from typing import Any


VARIANTS = (
    ("ungated", "No review gate", "weighted"),
    ("ess_only", "ESS only", "weighted_matched_ess_only"),
    ("support_only", "Local support only", "weighted_matched_support_only"),
    (
        "random_matched",
        "Random review (matched coverage)",
        "weighted_matched_random_review",
    ),
    (
        "score_margin_matched",
        "Score-margin review (matched coverage)",
        "weighted_matched_score_margin_review",
    ),
    ("ess_support", "ESS OR local support", "weighted_matched_ess_support"),
)
METRICS = (
    "automatic_coverage",
    "automatic_normal_coverage",
    "automatic_anomalous_coverage",
    "false_alarm_rate_total_normal",
    "miss_rate_total_anomalous",
    "false_alarm_rate_auto_normal",
    "miss_rate_auto_anomalous",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", action="append", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-markdown", type=Path, required=True)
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


def find_results(roots: list[Path]) -> list[Path]:
    return sorted(
        {
            path.resolve()
            for root in roots
            for path in root.rglob("result.json")
            if path.parent.name == "mixed" and path.parent.parent.name == "shiftsafe"
        }
    )


def validate_primary(payload: dict[str, Any], path: Path) -> None:
    expected = {
        "status": "complete",
        "target_pool_mode": "mixed",
        "alpha": 0.05,
        "weight_clip": [0.05, 20.0],
    }
    for key, value in expected.items():
        if payload.get(key) != value:
            raise ValueError(
                f"Primary contract mismatch for {key} in {path}: "
                f"{payload.get(key)!r} != {value!r}"
            )
    if payload.get("analysis_tag") not in (None, ""):
        raise ValueError(f"Sensitivity result supplied as primary: {path}")
    if payload.get("randomized_conformal", {}).get("repeats") != 256:
        raise ValueError(f"Expected 256 randomized repetitions in {path}.")


def mean_value(summary: dict[str, Any] | None) -> float | None:
    return None if summary is None else float(summary["mean"])


def metrics_for(metrics: dict[str, Any]) -> dict[str, float | None]:
    return {
        "automatic_coverage": float(metrics["automatic_coverage"]),
        "automatic_normal_coverage": mean_value(
            metrics["automatic_normal_coverage"]
        ),
        "automatic_anomalous_coverage": mean_value(
            metrics["automatic_anomalous_coverage"]
        ),
        "false_alarm_rate_total_normal": mean_value(
            metrics["false_alarm_rate_total_normal"]
        ),
        "miss_rate_total_anomalous": mean_value(
            metrics["miss_rate_total_anomalous"]
        ),
        "false_alarm_rate_auto_normal": mean_value(
            metrics["false_alarm_rate_auto_normal"]
        ),
        "miss_rate_auto_anomalous": mean_value(
            metrics["miss_rate_auto_anomalous"]
        ),
    }


def optional_mean(values: list[float | None]) -> float | None:
    finite = [float(value) for value in values if value is not None]
    return mean(finite) if finite else None


def scalar_summary(values: list[float | None]) -> dict[str, float | int | None]:
    finite = [float(value) for value in values if value is not None]
    return {
        "n": len(finite),
        "mean": mean(finite) if finite else None,
        "sample_std": stdev(finite) if len(finite) > 1 else None,
        "min": min(finite) if finite else None,
        "max": max(finite) if finite else None,
    }


def summarize(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[(row["detector"], row["category"], row["variant"])].append(row)

    rank = {key: index for index, (key, _, _) in enumerate(VARIANTS)}
    output = []
    for (detector, category, variant), group in sorted(
        grouped.items(), key=lambda item: (item[0][0], item[0][1], rank[item[0][2]])
    ):
        by_seed: dict[int, list[dict[str, Any]]] = defaultdict(list)
        for row in group:
            by_seed[int(row["seed"])].append(row)
        per_seed = []
        for seed, seed_rows in sorted(by_seed.items()):
            per_seed.append(
                {
                    "seed": seed,
                    "target_shift_count": len(seed_rows),
                    **{
                        metric: optional_mean([row[metric] for row in seed_rows])
                        for metric in METRICS
                    },
                }
            )
        label = next(label for key, label, _ in VARIANTS if key == variant)
        output.append(
            {
                "detector": detector,
                "category": category,
                "variant": variant,
                "variant_label": label,
                "seeds": [item["seed"] for item in per_seed],
                "per_seed_macro_over_target_shifts": per_seed,
                "metrics": {
                    metric: scalar_summary([item[metric] for item in per_seed])
                    for metric in METRICS
                },
            }
        )
    return output


def matched_deltas(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_cell = {
        (row["run_id"], row["seed"], row["shift"], row["variant"]): row
        for row in rows
    }
    deltas = []
    for row in rows:
        if row["variant"] != "ess_support":
            continue
        for comparator in ("random_matched", "score_margin_matched"):
            other = by_cell[(row["run_id"], row["seed"], row["shift"], comparator)]
            if abs(row["automatic_coverage"] - other["automatic_coverage"]) > 1e-12:
                raise ValueError(
                    "Matched-workload coverage mismatch for "
                    f"{row['run_id']} shift {row['shift']}: "
                    f"{row['automatic_coverage']} != {other['automatic_coverage']}"
                )
            deltas.append(
                {
                    "run_id": row["run_id"],
                    "detector": row["detector"],
                    "category": row["category"],
                    "seed": row["seed"],
                    "shift": row["shift"],
                    "comparator": comparator,
                    "automatic_coverage": row["automatic_coverage"],
                    "delta_population_far_full_minus_comparator": (
                        row["false_alarm_rate_total_normal"]
                        - other["false_alarm_rate_total_normal"]
                    ),
                    "delta_defect_escape_full_minus_comparator": (
                        row["miss_rate_total_anomalous"]
                        - other["miss_rate_total_anomalous"]
                    ),
                }
            )
    return deltas


def percent(item: dict[str, Any], metric: str) -> str:
    summary = item["metrics"][metric]
    if summary["mean"] is None:
        return "NA"
    value = 100 * float(summary["mean"])
    if summary["sample_std"] is None:
        return f"{value:.2f}"
    return f"{value:.2f} +/- {100 * float(summary['sample_std']):.2f}"


def markdown(summaries: list[dict[str, Any]], skipped: list[str]) -> str:
    lines = [
        "# Matched-Workload Review Controls (Interim)",
        "",
        "Named target shifts are macro-averaged within each seed before seeds "
        "are summarized. Random and score-margin controls have exactly the "
        "same automatic count as the ESS OR local-support gate within every "
        "shift and randomization repeat.",
        "",
        "| Detector | Category | Variant | Seeds | Auto | Auto normal | Auto anomaly | Population FAR | Defect escape | Selective FAR | Selective miss |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for item in summaries:
        lines.append(
            "| {detector} | {category} | {variant_label} | {seeds} | {auto} | "
            "{auto_normal} | {auto_anomaly} | {far} | {escape} | {sfar} | "
            "{smiss} |".format(
                detector=item["detector"],
                category=item["category"],
                variant_label=item["variant_label"],
                seeds=", ".join(str(seed) for seed in item["seeds"]),
                auto=percent(item, "automatic_coverage"),
                auto_normal=percent(item, "automatic_normal_coverage"),
                auto_anomaly=percent(item, "automatic_anomalous_coverage"),
                far=percent(item, "false_alarm_rate_total_normal"),
                escape=percent(item, "miss_rate_total_anomalous"),
                sfar=percent(item, "false_alarm_rate_auto_normal"),
                smiss=percent(item, "miss_rate_auto_anomalous"),
            )
        )
    lines.extend(
        [
            "",
            "A lower population error at lower class-conditional automatic "
            "coverage is a triage effect, not an accuracy gain. Selective "
            "rates and class-conditional coverage must be interpreted together.",
        ]
    )
    if skipped:
        lines.extend(
            [
                "",
                f"Skipped {len(skipped)} legacy result file(s) that predate "
                "the matched-workload schema; they must be reprocessed before "
                "the final table.",
            ]
        )
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    paths = find_results(args.root)
    if not paths:
        raise FileNotFoundError("No primary shiftsafe/mixed/result.json files found.")

    rows: list[dict[str, Any]] = []
    included = []
    skipped = []
    required = {selector for _, _, selector in VARIANTS}
    for path in paths:
        payload = json.loads(path.read_text(encoding="utf-8"))
        validate_primary(payload, path)
        target_shifts = [shift for shift in payload["shifts"] if shift["shift"] != 0]
        if not target_shifts or any(
            not required.issubset(
                shift["randomized_conformal_monte_carlo"].keys()
            )
            for shift in target_shifts
        ):
            skipped.append(str(path))
            continue
        included.append(str(path))
        run_id = str(payload["run_id"])
        seed = int(payload["randomized_conformal"]["base_seed"])
        detector = detector_name(run_id)
        category = category_name(run_id)
        for shift in target_shifts:
            methods = shift["randomized_conformal_monte_carlo"]
            for variant, _, selector in VARIANTS:
                rows.append(
                    {
                        "result_path": str(path),
                        "run_id": run_id,
                        "detector": detector,
                        "category": category,
                        "seed": seed,
                        "shift": int(shift["shift"]),
                        "variant": variant,
                        **metrics_for(methods[selector]),
                    }
                )

    if not rows:
        raise RuntimeError("No result file contains the matched-workload schema.")
    summaries = summarize(rows)
    deltas = matched_deltas(rows)
    output = {
        "artifact_type": "matched_workload_review_control_analysis",
        "status": "complete",
        "primary_contract": {
            "target_pool_mode": "mixed",
            "alpha": 0.05,
            "weight_clip": [0.05, 20.0],
            "randomization_repeats": 256,
            "coverage_match": "exact within run, target shift, and repeat",
            "aggregation": "target shifts within seed, then seeds",
        },
        "included_result_files": included,
        "skipped_legacy_result_files": skipped,
        "rows": rows,
        "matched_deltas": deltas,
        "group_summaries": summaries,
    }
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output_json.with_suffix(args.output_json.suffix + ".tmp")
    temporary.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    temporary.replace(args.output_json)
    args.output_markdown.write_text(markdown(summaries, skipped), encoding="utf-8")
    print(
        json.dumps(
            {
                "included_result_files": len(included),
                "skipped_legacy_result_files": len(skipped),
                "target_shift_rows": len(rows) // len(VARIANTS),
                "matched_delta_rows": len(deltas),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
