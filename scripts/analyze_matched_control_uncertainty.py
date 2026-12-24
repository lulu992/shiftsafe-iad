#!/usr/bin/env python3
"""Paired hierarchical-bootstrap intervals for the gate-minus-control differences.

Inputs are the per-(run, shift) matched deltas written by
``analyze_matched_review_controls.py``: the randomized ESS/support route minus a
workload-matched random-review or score-margin control, both at the identical
automatic count. The point estimate macro-averages target shifts within each
seed and then averages seeds, as in the paper tables. The interval resamples
seeds with replacement and then target shifts within each sampled seed
(10,000 replicates, fixed generator seed), matching the paper's calibration
bootstrap. With so few seeds the intervals are descriptive.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import random
from statistics import mean, quantiles
from typing import Any


DELTAS = (
    ("delta_defect_escape_full_minus_comparator", "defect_escape"),
    ("delta_population_far_full_minus_comparator", "population_far"),
)
COMPARATOR_LABELS = {
    "random_matched": "Random review",
    "score_margin_matched": "Score-margin review",
}
CATEGORY_LABELS = {
    "metal_parts": "Metal parts",
    "pcb": "PCB",
    "piled_bags": "Piled bags",
    "aebad_s": "AeBAD-S",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-markdown", type=Path, required=True)
    parser.add_argument("--replicates", type=int, default=10_000)
    parser.add_argument("--seed", type=int, default=20260719)
    return parser.parse_args()


def macro(cells: dict[int, list[float]]) -> float:
    return mean(mean(values) for values in cells.values())


def hierarchical_bootstrap(
    cells: dict[int, list[float]], replicates: int, rng: random.Random
) -> list[float]:
    groups = [cells[seed] for seed in sorted(cells)]
    draws = []
    for _ in range(replicates):
        sampled = rng.choices(groups, k=len(groups))
        draws.append(mean(mean(rng.choices(group, k=len(group))) for group in sampled))
    return draws


def percentile_interval(draws: list[float]) -> tuple[float, float]:
    cuts = quantiles(draws, n=40, method="inclusive")
    return cuts[0], cuts[-1]


def comparator_levels(payload: dict[str, Any]) -> dict[tuple[str, str, str], float]:
    """Seed-averaged defect escape of the gate and of each matched control."""
    variants = {
        "ess_support": "gate",
        "random_matched": "random_matched",
        "score_margin_matched": "score_margin_matched",
    }
    levels = {}
    for item in payload["group_summaries"]:
        variant = item["variant"]
        if variant in variants:
            levels[(item["detector"], item["category"], variants[variant])] = float(
                item["metrics"]["miss_rate_total_anomalous"]["mean"]
            )
    return levels


def main() -> int:
    args = parse_args()
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    grouped: dict[tuple[str, str, str], dict[str, dict[int, list[float]]]] = defaultdict(
        lambda: defaultdict(lambda: defaultdict(list))
    )
    coverage: dict[tuple[str, str, str], list[float]] = defaultdict(list)
    for row in payload["matched_deltas"]:
        key = (row["detector"], row["category"], row["comparator"])
        coverage[key].append(float(row["automatic_coverage"]))
        for field, name in DELTAS:
            grouped[key][name][int(row["seed"])].append(float(row[field]))

    rng = random.Random(args.seed)
    levels = comparator_levels(payload)
    seed_count = len({int(row["seed"]) for row in payload["matched_deltas"]})
    results = []
    for (detector, category, comparator), metrics in sorted(grouped.items()):
        entry: dict[str, Any] = {
            "detector": detector,
            "category": category,
            "comparator": comparator,
            "mean_automatic_coverage": mean(coverage[(detector, category, comparator)]),
            "gate_defect_escape": levels.get((detector, category, "gate")),
            "comparator_defect_escape": levels.get((detector, category, comparator)),
        }
        for name, cells in metrics.items():
            flat = [value for values in cells.values() for value in values]
            draws = hierarchical_bootstrap(cells, args.replicates, rng)
            low, high = percentile_interval(draws)
            entry[name] = {
                "point_estimate": macro(cells),
                "ci95": [float(low), float(high)],
                "cells": len(flat),
                "cells_gate_lower": sum(value < 0 for value in flat),
                "cells_equal": sum(value == 0 for value in flat),
                "cells_gate_higher": sum(value > 0 for value in flat),
            }
        results.append(entry)

    out = {
        "artifact_type": "matched_control_paired_uncertainty",
        "source": str(args.input),
        "bootstrap": {
            "replicates": args.replicates,
            "generator_seed": args.seed,
            "scheme": "resample seeds, then target shifts within each sampled seed",
            "seeds": seed_count,
        },
        "groups": results,
    }
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Gate Minus Workload-Matched Controls",
        "",
        "Differences are the randomized ESS/support route minus the matched control "
        "at the identical automatic count, in percentage points (negative favours the "
        "gate). Point estimates macro-average target shifts within seed, then seeds. "
        f"Intervals: {args.replicates:,}-replicate hierarchical percentile bootstrap "
        f"(seeds, then shifts within seed); descriptive with {seed_count} seeds.",
        "",
        "| Detector | Category | Control | Auto coverage (%) | Escape: gate / control (%) | "
        "Δ escape (pp) [95% CI] | Δ FAR (pp) [95% CI] | Cells gate lower / equal / higher |",
        "|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for item in results:
        if item["mean_automatic_coverage"] == 0.0:
            continue
        esc, far = item["defect_escape"], item["population_far"]
        lines.append(
            f"| {item['detector']} | {CATEGORY_LABELS[item['category']]} | "
            f"{COMPARATOR_LABELS[item['comparator']]} | "
            f"{100 * item['mean_automatic_coverage']:.1f} | "
            f"{100 * item['gate_defect_escape']:.2f} / {100 * item['comparator_defect_escape']:.2f} | "
            f"{100 * esc['point_estimate']:.2f} [{100 * esc['ci95'][0]:.2f}, {100 * esc['ci95'][1]:.2f}] | "
            f"{100 * far['point_estimate']:.2f} [{100 * far['ci95'][0]:.2f}, {100 * far['ci95'][1]:.2f}] | "
            f"{esc['cells_gate_lower']} / {esc['cells_equal']} / {esc['cells_gate_higher']} |"
        )
    lines.extend(
        [
            "",
            "Groups with zero automatic coverage (PCB, piled bags) are omitted: the gate "
            "and both controls review every image there, so every difference is zero.",
            "",
        ]
    )
    args.output_markdown.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {args.output_json} and {args.output_markdown}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
