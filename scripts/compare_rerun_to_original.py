#!/usr/bin/env python3
"""Compare a re-executed run matrix against the original frozen matrix.

For every run present in both roots, compares per-shift benchmark-reported image
AUROC (detector ``result.json``), raw-score image AUROC, domain-classifier AUROC,
calibration ESS ratio, and compound-gate automatic coverage (primary mixed-pool
``shiftsafe/mixed/result.json``).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original-root", type=Path, required=True)
    parser.add_argument("--rerun-root", action="append", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-markdown", type=Path, required=True)
    return parser.parse_args()


def run_dirs(root: Path) -> dict[str, Path]:
    return {
        path.parent.name: path.parent
        for path in root.rglob("result.json")
        if path.parent.parent.name != "shiftsafe" and (path.parent / "shiftsafe").is_dir()
    }


def per_shift(run_dir: Path) -> dict[int, dict[str, float]]:
    detector = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
    audit = json.loads(
        (run_dir / "shiftsafe" / "mixed" / "result.json").read_text(encoding="utf-8")
    )
    values: dict[int, dict[str, float]] = {}
    for item in detector["results"]:
        metrics = item["metrics"][0] if isinstance(item["metrics"], list) else item["metrics"]
        values[int(item["shift"])] = {"reported_auroc": float(metrics["image_AUROC"])}
    for shift in audit["shifts"]:
        row = values.setdefault(int(shift["shift"]), {})
        row["raw_auroc"] = float(shift["image_auroc"])
        row["domain_auc"] = float(shift["density_ratio"]["domain_auc"])
        row["ess_ratio"] = float(shift["density_ratio"]["calibration_ess_ratio"])
        row["gate_coverage"] = float(
            shift["weighted_conformal_ess_support_gate"]["automatic_coverage"]
        )
    return values


def main() -> int:
    args = parse_args()
    original = run_dirs(args.original_root)
    rerun: dict[str, Path] = {}
    for root in args.rerun_root:
        rerun.update(run_dirs(root))
    common = sorted(set(original) & set(rerun))
    if not common:
        raise SystemExit("No run present in both roots.")
    rows: list[dict[str, Any]] = []
    for run_id in common:
        before, after = per_shift(original[run_id]), per_shift(rerun[run_id])
        for shift in sorted(set(before) & set(after)):
            row: dict[str, Any] = {"run_id": run_id, "shift": shift}
            for key in ("reported_auroc", "raw_auroc", "domain_auc", "ess_ratio", "gate_coverage"):
                if key in before[shift] and key in after[shift]:
                    row[f"{key}_original"] = before[shift][key]
                    row[f"{key}_rerun"] = after[shift][key]
                    row[f"{key}_abs_diff"] = abs(after[shift][key] - before[shift][key])
            rows.append(row)
    keys = ("reported_auroc", "raw_auroc", "domain_auc", "ess_ratio", "gate_coverage")
    summary = {
        key: {
            "max_abs_diff": max(row[f"{key}_abs_diff"] for row in rows if f"{key}_abs_diff" in row),
            "mean_abs_diff": sum(row[f"{key}_abs_diff"] for row in rows if f"{key}_abs_diff" in row)
            / sum(1 for row in rows if f"{key}_abs_diff" in row),
        }
        for key in keys
    }
    payload = {
        "artifact_type": "rerun_reproduction_check",
        "runs_compared": common,
        "runs_only_in_original": sorted(set(original) - set(rerun)),
        "runs_only_in_rerun": sorted(set(rerun) - set(original)),
        "summary": summary,
        "rows": rows,
    }
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# Rerun Reproduction Check",
        "",
        f"Runs compared: {len(common)}; shift rows: {len(rows)}.",
        "",
        "| Quantity | Max abs diff | Mean abs diff |",
        "|---|---:|---:|",
        *(
            f"| {key} | {summary[key]['max_abs_diff']:.4f} | {summary[key]['mean_abs_diff']:.4f} |"
            for key in keys
        ),
        "",
        "| Run | Shift | Reported AUROC (orig / rerun) | Raw AUROC (orig / rerun) | "
        "ESS ratio (orig / rerun) | Gate coverage (orig / rerun) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        def pair(key: str, digits: int = 4) -> str:
            if f"{key}_original" not in row:
                return "n/a"
            return f"{row[f'{key}_original']:.{digits}f} / {row[f'{key}_rerun']:.{digits}f}"

        lines.append(
            f"| {row['run_id']} | {row['shift']} | {pair('reported_auroc')} | "
            f"{pair('raw_auroc')} | {pair('ess_ratio', 3)} | {pair('gate_coverage', 3)} |"
        )
    args.output_markdown.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {args.output_json} and {args.output_markdown}")
    for key in keys:
        print(f"{key}: max |diff| = {summary[key]['max_abs_diff']:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
