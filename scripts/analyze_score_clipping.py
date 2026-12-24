#!/usr/bin/env python3
"""How Anomalib's source-range normalization ties shifted target scores.

Anomalib reports image AUROC on normalized scores
    s_norm = clip((s - t) / (max - min) + 0.5, 0, 1),
where t, min and max come from source validation predictions. The checkpoints
do not keep these statistics, so this audit bounds them with the raw source
scores exported for the run (``embeddings/source-all.npz``):

* a target score s is clipped to 1 for any t in [min, max] when
  s >= 1.5 max - 0.5 min;
* it is clipped to 0 for any such t when s <= 1.5 min - 0.5 max.

The exported source range is a proxy, not Anomalib's own statistics: those come
from the last validation pass, while EfficientAD updates its map-normalization
quantiles at the end of training, so the shares below are diagnostic rather
than exact. A reported AUROC of exactly 0.5 with both classes present is the
direct signature of complete ties.

For every target shift the audit reports the reported (normalized) AUROC from
``score-consistency.json``, the raw-score AUROC, the share of target images
beyond each bound, and the share of target images above the source maximum.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean
from typing import Any

import numpy as np


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", action="append", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-markdown", type=Path, required=True)
    return parser.parse_args()


def load_npz(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as archive:
        return {name: archive[name] for name in archive.files}


def main() -> int:
    args = parse_args()
    runs = sorted(
        {
            path.parent
            for root in args.root
            for path in root.glob("*/score-consistency.json")
        }
    )
    rows: list[dict[str, Any]] = []
    for run in runs:
        audit = json.loads((run / "score-consistency.json").read_text(encoding="utf-8"))
        run_id = str(audit["run_id"])
        source = load_npz(run / "embeddings" / "source-all.npz")["pred_score"].astype(np.float64)
        low, high = float(source.min()), float(source.max())
        upper_bound = 1.5 * high - 0.5 * low
        lower_bound = 1.5 * low - 0.5 * high
        for item in audit["shifts"]:
            shift = int(item["shift"])
            target = load_npz(run / "embeddings" / f"shift-{shift}.npz")
            scores = target["pred_score"].astype(np.float64)
            rows.append(
                {
                    "run_id": run_id,
                    "detector": "PatchCore" if run_id.startswith("patchcore-") else "EfficientAD-S",
                    "shift": shift,
                    "target_images": int(len(scores)),
                    "reported_auroc": float(item["reported_image_auroc"]),
                    "raw_auroc": float(item["captured_auroc"]),
                    "reported_minus_raw": float(item["reported_image_auroc"]) - float(item["captured_auroc"]),
                    "source_min": low,
                    "source_max": high,
                    "share_above_source_max": float((scores > high).mean()),
                    "share_beyond_clip_to_1_bound": float((scores >= upper_bound).mean()),
                    "share_beyond_clip_to_0_bound": float((scores <= lower_bound).mean()),
                }
            )
    target_rows = [row for row in rows if row["shift"] != 0]
    by_detector = {}
    for detector in sorted({row["detector"] for row in target_rows}):
        subset = [row for row in target_rows if row["detector"] == detector]
        largest = max(subset, key=lambda row: abs(row["reported_minus_raw"]))
        by_detector[detector] = {
            "target_shift_runs": len(subset),
            "mean_reported_minus_raw": mean(row["reported_minus_raw"] for row in subset),
            "largest_absolute_change": largest,
            "shift_runs_fully_clipped_to_1": sum(
                row["share_beyond_clip_to_1_bound"] == 1.0 for row in subset
            ),
            "shift_runs_reported_exactly_half": sum(
                abs(row["reported_auroc"] - 0.5) < 1e-6 for row in subset
            ),
            "mean_share_beyond_clip_to_1_bound": mean(
                row["share_beyond_clip_to_1_bound"] for row in subset
            ),
        }
    payload = {
        "artifact_type": "score_clipping_audit",
        "bound_note": (
            "Clip bounds use the exported raw source score range as a proxy for "
            "Anomalib's validation statistics (not stored in the checkpoints), "
            "with the least favourable threshold t; shares are diagnostic, not exact."
        ),
        "run_count": len(runs),
        "summary": by_detector,
        "rows": rows,
    }
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# Score-Space Clipping Audit",
        "",
        payload["bound_note"],
        "",
        "| Detector | Target shift-runs | Mean reported - raw AUROC (pp) | "
        "Shift-runs with all targets beyond the clip-to-1 bound | Reported AUROC exactly 0.5 | "
        "Mean share beyond the clip-to-1 bound |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for detector, item in by_detector.items():
        lines.append(
            f"| {detector} | {item['target_shift_runs']} | "
            f"{100 * item['mean_reported_minus_raw']:.2f} | "
            f"{item['shift_runs_fully_clipped_to_1']} | "
            f"{item['shift_runs_reported_exactly_half']} | "
            f"{100 * item['mean_share_beyond_clip_to_1_bound']:.1f}% |"
        )
    lines.extend(
        [
            "",
            "## Target shift-runs whose reported AUROC is within 1e-6 of 0.5 or moves by more than 10 pp",
            "",
            "| Run | Shift | Reported | Raw | Reported - raw (pp) | Above source max | Beyond clip-to-1 bound |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in target_rows:
        if abs(row["reported_auroc"] - 0.5) < 1e-6 or abs(row["reported_minus_raw"]) > 0.10:
            lines.append(
                f"| {row['run_id']} | {row['shift']} | {row['reported_auroc']:.4f} | "
                f"{row['raw_auroc']:.4f} | {100 * row['reported_minus_raw']:+.1f} | "
                f"{100 * row['share_above_source_max']:.1f}% | "
                f"{100 * row['share_beyond_clip_to_1_bound']:.1f}% |"
            )
    lines.append("")
    args.output_markdown.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {args.output_json} and {args.output_markdown}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
