#!/usr/bin/env python3
"""Calibration-set size needed for finite query-weighted conformal thresholds.

For a query with importance weight w* and calibration weights summing to W, the
query-weighted threshold of evaluate_shiftsafe.py is finite only when
(1 - alpha)(W + w*) <= W, that is when w* <= alpha W / (1 - alpha). Enlarging the
calibration set while keeping its weight profile scales W with n, so a query
needs at least

    n_min(x*) = ceil((1 - alpha) / alpha * w* / mean(w_cal))

calibration images. This script re-derives the primary mixed-pool weights of
every run exactly as evaluate_shiftsafe.py does, checks that n_min <= n
reproduces the stored finite/infinite threshold pattern, and summarises the
calibration size each named shift would require.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import importlib.util
import json
import math
from pathlib import Path
import sys
from typing import Any

import numpy as np


SIZES = (36, 50, 100, 200, 500, 1000, 5000)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", action="append", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-markdown", type=Path, required=True)
    return parser.parse_args()


def load_evaluator():
    path = Path(__file__).resolve().parent / "evaluate_shiftsafe.py"
    spec = importlib.util.spec_from_file_location("evaluate_shiftsafe", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def detector_name(run_id: str) -> str:
    return "PatchCore" if run_id.startswith("patchcore-") else "EfficientAD-S"


def category_name(run_id: str) -> str:
    for category in ("metal_parts", "pcb", "piled_bags", "aebad_s"):
        if category in run_id:
            return category
    raise ValueError(run_id)


def main() -> int:
    args = parse_args()
    ev = load_evaluator()
    from shiftsafe_iad.calibration.density_ratio import crossfit_density_ratio

    rows: list[dict[str, Any]] = []
    mismatches = 0
    for root in args.root:
        for primary in sorted(root.glob("*/shiftsafe/mixed/result.json")):
            run_dir = primary.parent.parent.parent
            payload = json.loads(primary.read_text(encoding="utf-8"))
            if payload.get("status") != "complete":
                continue
            alpha = float(payload["alpha"])
            seed = int(payload["randomized_conformal"]["base_seed"])
            embedding_root = run_dir / "embeddings"
            source_all = ev.load_npz(embedding_root / "source-all.npz")
            source_calibration = ev.load_npz(embedding_root / "source-calibration.npz")
            n_cal = len(source_calibration["pred_score"])
            stored = {int(s["shift"]): s for s in payload["shifts"]}
            for shift in sorted(stored):
                target = ev.load_npz(embedding_root / f"shift-{shift}.npz")
                mask = ev.select_target_reference(target, "mixed", 0.5)
                ratio = crossfit_density_ratio(
                    source_all["feature"], target["feature"], target_reference_mask=mask,
                    pca_components=int(payload["pca_components"]),
                    weight_clip=tuple(float(v) for v in payload["weight_clip"]),
                    random_state=seed,
                )
                calibration_weights = ev.calibration_weights_from_source(
                    source_all, source_calibration, ratio.source_weights
                )
                mean_weight = float(np.mean(calibration_weights))
                n_min = np.ceil((1 - alpha) / alpha * ratio.target_weights / mean_weight - 1e-9)
                predicted_infinite = int((n_min > n_cal).sum())
                stored_infinite = int(stored[shift]["support"]["infinite_weighted_threshold_count"])
                mismatches += int(predicted_infinite != stored_infinite)
                rows.append(
                    {
                        "run_id": payload["run_id"],
                        "detector": detector_name(payload["run_id"]),
                        "category": category_name(payload["run_id"]),
                        "seed": seed,
                        "shift": shift,
                        "n_calibration": n_cal,
                        "alpha": alpha,
                        "mean_calibration_weight": mean_weight,
                        "query_weight_median_relative": float(np.median(ratio.target_weights) / mean_weight),
                        "n_min_median": float(np.median(n_min)),
                        "n_min_p90": float(np.percentile(n_min, 90)),
                        "n_min_max": float(np.max(n_min)),
                        "finite_share_at": {
                            str(size): float(np.mean(n_min <= size)) for size in (*SIZES, n_cal)
                        },
                        "infinite_predicted": predicted_infinite,
                        "infinite_stored": stored_infinite,
                    }
                )

    grouped: dict[tuple[str, str, int], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[(row["detector"], row["category"], row["shift"])].append(row)
    summary = [
        {
            "detector": d,
            "category": c,
            "shift": s,
            "runs": len(g),
            "n_calibration": sorted({r["n_calibration"] for r in g}),
            "n_min_median": float(np.median([r["n_min_median"] for r in g])),
            "n_min_p90": float(np.median([r["n_min_p90"] for r in g])),
            "finite_share_at": {
                str(size): float(np.mean([r["finite_share_at"][str(size)] for r in g])) for size in SIZES
            },
        }
        for (d, c, s), g in sorted(grouped.items())
    ]
    out = {
        "artifact_type": "calibration_size_requirement",
        "rule": "finite weighted threshold iff n >= ceil((1-alpha)/alpha * w_query / mean(w_cal))",
        "rows_checked": len(rows),
        "rows_where_rule_disagrees_with_stored_thresholds": mismatches,
        "rows": rows,
        "summary": summary,
    }
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Calibration Size Needed for Finite Weighted Thresholds",
        "",
        f"Rule checked against the stored thresholds on {len(rows)} run-shift rows; "
        f"disagreements: {mismatches}. `n_min` is the smallest calibration set (same weight "
        "profile) for which a query's weighted threshold is finite at the primary alpha. "
        "Values are medians over runs.",
        "",
        "| Detector | Category | Shift | Calib. n | Median n_min | 90th pct n_min | "
        + " | ".join(f"Finite at n={s}" for s in SIZES)
        + " |",
        "|---|---|---:|---:|---:|---:|" + "---:|" * len(SIZES),
    ]
    for item in summary:
        lines.append(
            f"| {item['detector']} | {item['category']} | {item['shift']} | "
            f"{'/'.join(str(n) for n in item['n_calibration'])} | {item['n_min_median']:.0f} | "
            f"{item['n_min_p90']:.0f} | "
            + " | ".join(f"{100 * item['finite_share_at'][str(s)]:.0f}%" for s in SIZES)
            + " |"
        )
    args.output_markdown.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"rows={len(rows)} disagreements={mismatches}")
    return 0 if mismatches == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
