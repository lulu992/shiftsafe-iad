#!/usr/bin/env python3
"""Tabulate density-ratio and target-reference-pool diagnostics per named shift.

Reads the stored shiftsafe result of every run and target-pool regime and
reports, per detector, category, and target shift, across seeds:

* the cross-fitted domain-classifier AUROC and normalized source-weight summary;
* the calibration ESS ratio and whether it is degenerate (all source weights
  equal, which makes the Kish ratio exactly one even under complete separation);
* the local-support failure rate;
* the target-reference pool size and its diagnostic anomaly fraction for the
  mixed, score-trimmed, and oracle-normal regimes.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean, stdev
from typing import Any


REGIMES = (
    ("mixed", "mixed"),
    ("score-trimmed-f50", "score_trimmed"),
    ("oracle-normal", "oracle_normal"),
)
CATEGORY_LABELS = {
    "metal_parts": "Metal parts",
    "pcb": "PCB",
    "piled_bags": "Piled bags",
    "aebad_s": "AeBAD-S",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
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
    for category in CATEGORY_LABELS:
        if category in run_id:
            return category
    raise ValueError(f"Cannot infer category from run_id: {run_id}")


def summary(values: list[float]) -> dict[str, float | int | None]:
    return {
        "n_seeds": len(values),
        "mean": mean(values),
        "sample_std": stdev(values) if len(values) > 1 else None,
        "min": min(values),
        "max": max(values),
    }


def collect(root: Path) -> list[dict[str, Any]]:
    rows = []
    for run_dir in sorted(path for path in root.iterdir() if path.is_dir()):
        for directory, mode in REGIMES:
            path = run_dir / "shiftsafe" / directory / "result.json"
            if not path.is_file():
                raise FileNotFoundError(path)
            payload = json.loads(path.read_text(encoding="utf-8"))
            if payload.get("status") != "complete" or payload.get("target_pool_mode") != mode:
                raise ValueError(f"Unexpected regime contract in {path}")
            run_id = str(payload["run_id"])
            for shift in payload["shifts"]:
                if int(shift["shift"]) == 0:
                    continue
                ratio = shift["density_ratio"]
                support = shift["support"]
                counts = shift["weighted_conformal_matched_local_support"]
                rows.append(
                    {
                        "run_id": run_id,
                        "detector": detector_name(run_id),
                        "category": category_name(run_id),
                        "seed": int(payload["randomized_conformal"]["base_seed"]),
                        "regime": mode,
                        "shift": int(shift["shift"]),
                        "source_calibration_size": int(payload["source_calibration_size"]),
                        "target_images": int(counts["num_images"]),
                        "target_normal_images": int(counts["normal_images"]),
                        "target_anomalous_images": int(counts["anomalous_images"]),
                        "target_reference_count": int(ratio["target_reference_count"]),
                        "target_reference_anomaly_fraction": float(
                            ratio["target_reference_anomaly_fraction_diagnostic"]
                        ),
                        "domain_auc": float(ratio["domain_auc"]),
                        "source_weight_min": float(ratio["source_weight_min"]),
                        "source_weight_median": float(ratio["source_weight_median"]),
                        "source_weight_max": float(ratio["source_weight_max"]),
                        "calibration_ess_ratio": float(ratio["calibration_ess_ratio"]),
                        "degenerate_equal_weights": float(ratio["source_weight_min"])
                        == float(ratio["source_weight_max"]),
                        "unsupported_rate": float(support["unsupported_rate"]),
                    }
                )
    return rows


def summarize(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str, int], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[(row["regime"], row["detector"], row["category"], row["shift"])].append(row)
    regime_rank = {mode: rank for rank, (_, mode) in enumerate(REGIMES)}
    output = []
    for (regime, detector, category, shift), group in sorted(
        grouped.items(), key=lambda item: (regime_rank[item[0][0]], *item[0][1:])
    ):
        output.append(
            {
                "regime": regime,
                "detector": detector,
                "category": category,
                "shift": shift,
                "seeds": sorted(row["seed"] for row in group),
                "source_calibration_size": sorted({row["source_calibration_size"] for row in group}),
                "target_images": sorted({row["target_images"] for row in group}),
                "target_normal_images": sorted({row["target_normal_images"] for row in group}),
                "target_anomalous_images": sorted(
                    {row["target_anomalous_images"] for row in group}
                ),
                "degenerate_equal_weight_seeds": sum(
                    int(row["degenerate_equal_weights"]) for row in group
                ),
                **{
                    key: summary([float(row[key]) for row in group])
                    for key in (
                        "target_reference_count",
                        "target_reference_anomaly_fraction",
                        "domain_auc",
                        "source_weight_min",
                        "source_weight_median",
                        "source_weight_max",
                        "calibration_ess_ratio",
                        "unsupported_rate",
                    )
                },
            }
        )
    return output


def mean_sd(item: dict[str, Any], scale: float = 1.0, digits: int = 3) -> str:
    value = scale * float(item["mean"])
    if item["sample_std"] is None:
        return f"{value:.{digits}f}"
    return f"{value:.{digits}f} ± {scale * float(item['sample_std']):.{digits}f}"


def markdown(groups: list[dict[str, Any]]) -> str:
    seed_counts = sorted({len(item["seeds"]) for item in groups})
    seed_text = " or ".join(str(count) for count in seed_counts)
    lines = [
        "# Density-Ratio and Target-Reference Diagnostics",
        "",
        f"Mean ± sample standard deviation across the {seed_text} detector seeds. Source "
        "weights are clipped to [0.05, 20] and divided by the mean source weight. "
        "`Equal-weight seeds` counts seeds whose normalized source weights are all "
        "identical; the Kish ESS ratio is then exactly 1 by construction, even when "
        "the domain classifier separates source and target completely.",
        "",
        "## Primary mixed pool: density ratio, ESS, and support",
        "",
        "| Detector | Category | Shift | Calib. n | Domain AUROC | Weight max | "
        "ESS ratio | Equal-weight seeds | Unsupported (%) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for item in groups:
        if item["regime"] != "mixed":
            continue
        lines.append(
            f"| {item['detector']} | {CATEGORY_LABELS[item['category']]} | {item['shift']} | "
            f"{'/'.join(str(n) for n in item['source_calibration_size'])} | "
            f"{mean_sd(item['domain_auc'])} | {mean_sd(item['source_weight_max'], digits=1)} | "
            f"{mean_sd(item['calibration_ess_ratio'])} | "
            f"{item['degenerate_equal_weight_seeds']}/{len(item['seeds'])} | "
            f"{mean_sd(item['unsupported_rate'], scale=100.0, digits=1)} |"
        )
    lines.extend(
        [
            "",
            "## Target-reference pools: size and diagnostic anomaly fraction",
            "",
            "| Detector | Category | Shift | Target images (normal/anomalous) | "
            "Mixed: n / anomalous (%) | Score-trimmed: n / anomalous (%) | "
            "Oracle-normal: n / anomalous (%) |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
    )
    by_key = {
        (item["regime"], item["detector"], item["category"], item["shift"]): item
        for item in groups
    }
    for item in groups:
        if item["regime"] != "mixed":
            continue
        key = (item["detector"], item["category"], item["shift"])
        cells = []
        for _, mode in REGIMES:
            pool = by_key[(mode, *key)]
            cells.append(
                f"{mean_sd(pool['target_reference_count'], digits=1)} / "
                f"{mean_sd(pool['target_reference_anomaly_fraction'], scale=100.0, digits=1)}"
            )
        lines.append(
            f"| {item['detector']} | {CATEGORY_LABELS[item['category']]} | {item['shift']} | "
            f"{'/'.join(str(n) for n in item['target_images'])} "
            f"({'/'.join(str(n) for n in item['target_normal_images'])}/"
            f"{'/'.join(str(n) for n in item['target_anomalous_images'])}) | "
            + " | ".join(cells)
            + " |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    rows = collect(args.root)
    groups = summarize(rows)
    payload = {
        "artifact_type": "density_ratio_and_reference_pool_diagnostics",
        "row_count": len(rows),
        "groups": groups,
    }
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    args.output_markdown.write_text(markdown(groups), encoding="utf-8")
    print(f"Wrote {args.output_json} and {args.output_markdown}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
