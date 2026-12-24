#!/usr/bin/env python3
"""Aggregate progressive review-gate ablations from primary calibration runs."""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean, stdev
from typing import Any


VARIANTS = (
    (
        "deterministic_resolution",
        "Deterministic: matched resolution",
        "weighted_conformal_matched_resolution",
    ),
    (
        "deterministic_resolution_support",
        "Deterministic: + local support",
        "weighted_conformal_matched_local_support",
    ),
    (
        "deterministic_full_gate",
        "Deterministic: + global ESS",
        "weighted_conformal_ess_support_gate",
    ),
    (
        "randomized_ungated",
        "Randomized: no support/ESS gate",
        "randomized:weighted",
    ),
    (
        "randomized_support_ess",
        "Randomized: + support/ESS",
        "randomized:weighted_matched_ess_support",
    ),
)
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
    if payload.get("randomized_conformal", {}).get("repeats") != 256:
        raise ValueError(f"Expected 256 randomized repetitions in {path}.")


def metrics_for(shift: dict[str, Any], selector: str) -> dict[str, float]:
    if selector.startswith("randomized:"):
        key = selector.split(":", maxsplit=1)[1]
        metrics = shift["randomized_conformal_monte_carlo"][key]
        values = {
            "automatic_coverage": float(metrics["automatic_coverage"]),
            "false_alarm_rate_total_normal": float(
                metrics["false_alarm_rate_total_normal"]["mean"]
            ),
            "miss_rate_total_anomalous": float(
                metrics["miss_rate_total_anomalous"]["mean"]
            ),
        }
    else:
        metrics = shift[selector]
        values = {metric: float(metrics[metric]) for metric in METRICS}
    if not all(0.0 <= value <= 1.0 for value in values.values()):
        raise ValueError(f"Operational metric outside [0, 1]: {values}")
    return values


def scalar_summary(values: list[float]) -> dict[str, float | int | None]:
    return {
        "n_seeds": len(values),
        "mean": mean(values),
        "sample_std": stdev(values) if len(values) > 1 else None,
        "min": min(values),
        "max": max(values),
    }


def summarize_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[(row["detector"], row["category"], row["variant"])].append(row)

    variant_rank = {key: rank for rank, (key, _, _) in enumerate(VARIANTS)}
    summaries = []
    ordered_groups = sorted(
        grouped.items(),
        key=lambda item: (item[0][0], item[0][1], variant_rank[item[0][2]]),
    )
    for (detector, category, variant), group in ordered_groups:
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
                        metric: mean(float(row[metric]) for row in seed_rows)
                        for metric in METRICS
                    },
                }
            )
        label = next(label for key, label, _ in VARIANTS if key == variant)
        summaries.append(
            {
                "detector": detector,
                "category": category,
                "variant": variant,
                "variant_label": label,
                "seeds": [item["seed"] for item in per_seed],
                "per_seed_macro_over_target_shifts": per_seed,
                "metrics": {
                    metric: scalar_summary(
                        [float(item[metric]) for item in per_seed]
                    )
                    for metric in METRICS
                },
            }
        )
    return summaries


def percent(summary: dict[str, Any], metric: str) -> str:
    item = summary["metrics"][metric]
    value = 100.0 * float(item["mean"])
    if item["sample_std"] is None:
        return f"{value:.2f}"
    return f"{value:.2f} +/- {100.0 * float(item['sample_std']):.2f}"


def markdown_table(summaries: list[dict[str, Any]]) -> str:
    lines = [
        "# Progressive Gate Ablation (Interim)",
        "",
        "Target shifts are macro-averaged within each seed before seeds are "
        "summarized. Randomized rows first average 256 Monte Carlo draws within "
        "each shift. Values are percentages; `+/-` is sample standard deviation "
        "across seeds when at least two seeds are available.",
        "",
        "| Detector | Category | Variant | Seeds | Auto coverage | FAR | Miss |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for item in summaries:
        lines.append(
            "| {detector} | {category} | {variant_label} | {seeds} | {coverage} | "
            "{far} | {miss} |".format(
                detector=item["detector"],
                category=item["category"],
                variant_label=item["variant_label"],
                seeds=", ".join(str(seed) for seed in item["seeds"]),
                coverage=percent(item, "automatic_coverage"),
                far=percent(item, "false_alarm_rate_total_normal"),
                miss=percent(item, "miss_rate_total_anomalous"),
            )
        )
    lines.extend(
        [
            "",
            "Zero FAR or miss at zero automatic coverage is a full-review failure, "
            "not a successful zero-error operating point.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    rows: list[dict[str, Any]] = []
    seen: set[tuple[str, int, str]] = set()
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
            for variant, _, selector in VARIANTS:
                identity = (run_id, shift_id, variant)
                if identity in seen:
                    raise ValueError(f"Duplicate gate-ablation row: {identity}")
                seen.add(identity)
                rows.append(
                    {
                        "result_path": str(path),
                        "run_id": run_id,
                        "detector": detector,
                        "category": category,
                        "seed": seed,
                        "shift": shift_id,
                        "variant": variant,
                        **metrics_for(shift, selector),
                    }
                )

    summaries = summarize_rows(rows)
    payload = {
        "artifact_type": "progressive_review_gate_ablation",
        "status": "complete",
        "primary_contract": {
            "target_pool_mode": "mixed",
            "analysis_tag": None,
            "alpha": 0.05,
            "weight_clip": [0.05, 20.0],
            "randomization_repeats": 256,
            "aggregation": "target shifts within seed, then seeds",
        },
        "result_file_count": len(result_paths),
        "target_shift_count": len(rows) // len(VARIANTS),
        "variant_count": len(VARIANTS),
        "rows": rows,
        "group_summaries": summaries,
    }
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    json_tmp = args.output_json.with_suffix(args.output_json.suffix + ".tmp")
    json_tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    json_tmp.replace(args.output_json)

    args.output_markdown.parent.mkdir(parents=True, exist_ok=True)
    markdown_tmp = args.output_markdown.with_suffix(
        args.output_markdown.suffix + ".tmp"
    )
    markdown_tmp.write_text(markdown_table(summaries), encoding="utf-8")
    markdown_tmp.replace(args.output_markdown)
    print(
        json.dumps(
            {
                "result_file_count": len(result_paths),
                "target_shift_count": payload["target_shift_count"],
                "variant_count": len(VARIANTS),
                "output_json": str(args.output_json),
                "output_markdown": str(args.output_markdown),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
