#!/usr/bin/env python3
"""Compare in-run score captures with checkpoint-reloaded embedding exports."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import pearsonr, spearmanr
from sklearn.metrics import roc_auc_score


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def load_jsonl(path: Path) -> dict[str, tuple[int, float]]:
    rows: dict[str, tuple[int, float]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        image_path = str(row["image_path"])
        if image_path in rows:
            raise ValueError(f"Duplicate image path in {path}: {image_path}")
        rows[image_path] = (int(row["gt_label"]), float(row["pred_score"]))
    return rows


def load_export(path: Path) -> dict[str, tuple[int, float]]:
    with np.load(path, allow_pickle=False) as archive:
        paths = archive["image_path"].astype(str)
        labels = archive["gt_label"].astype(int)
        scores = archive["pred_score"].astype(float)
    if not (len(paths) == len(labels) == len(scores)):
        raise ValueError(f"Mismatched array lengths in {path}")
    rows = {
        image_path: (int(label), float(score))
        for image_path, label, score in zip(paths, labels, scores, strict=True)
    }
    if len(rows) != len(paths):
        raise ValueError(f"Duplicate image path in {path}")
    return rows


def finite_float(value: Any) -> float | None:
    number = float(value)
    return number if np.isfinite(number) else None


def main() -> int:
    args = parse_args()
    run = json.loads((args.run_dir / "result.json").read_text(encoding="utf-8"))
    if run.get("status") != "complete":
        raise SystemExit("Run must be complete before score auditing.")

    shifts = []
    cumulative_labels: list[int] = []
    cumulative_scores: list[float] = []
    for result in run["results"]:
        shift = int(result["shift"])
        captured = load_jsonl(Path(result["scores_file"]))
        exported = load_export(args.run_dir / "embeddings" / f"shift-{shift}.npz")
        captured_paths = set(captured)
        exported_paths = set(exported)
        common_paths = sorted(captured_paths & exported_paths)
        label_mismatches = sum(
            captured[path][0] != exported[path][0] for path in common_paths
        )
        captured_labels = np.asarray(
            [captured[path][0] for path in common_paths], dtype=int
        )
        captured_scores = np.asarray(
            [captured[path][1] for path in common_paths], dtype=float
        )
        exported_scores = np.asarray(
            [exported[path][1] for path in common_paths], dtype=float
        )
        if len(np.unique(captured_labels)) != 2:
            raise ValueError(f"Shift {shift} does not contain both labels.")
        pearson = pearsonr(captured_scores, exported_scores)
        spearman = spearmanr(captured_scores, exported_scores)
        cumulative_labels.extend(captured_labels.tolist())
        cumulative_scores.extend(captured_scores.tolist())
        reported_metrics = result.get("metrics", [{}])
        reported_image_auroc = (
            reported_metrics[0].get("image_AUROC") if reported_metrics else None
        )
        shifts.append(
            {
                "shift": shift,
                "captured_count": len(captured),
                "exported_count": len(exported),
                "common_count": len(common_paths),
                "captured_only_count": len(captured_paths - exported_paths),
                "exported_only_count": len(exported_paths - captured_paths),
                "label_mismatch_count": label_mismatches,
                "captured_auroc": float(
                    roc_auc_score(captured_labels, captured_scores)
                ),
                "cumulative_captured_auroc": float(
                    roc_auc_score(cumulative_labels, cumulative_scores)
                ),
                "reported_image_auroc": (
                    None
                    if reported_image_auroc is None
                    else float(reported_image_auroc)
                ),
                "exported_auroc": float(
                    roc_auc_score(captured_labels, exported_scores)
                ),
                "pearson_r": finite_float(pearson.statistic),
                "spearman_rho": finite_float(spearman.statistic),
                "max_abs_score_delta": float(
                    np.max(np.abs(captured_scores - exported_scores))
                ),
            }
        )

    payload = {
        "artifact_type": "score_consistency_audit",
        "run_id": run["run_id"],
        "status": "complete",
        "captured_and_exported_score_space": (
            "raw_pre_postprocessor_pred_score"
        ),
        "reported_metric_score_space": "anomalib_postprocessed_clipped_0_1",
        "interpretation": (
            "Raw capture and checkpoint export should preserve rank. Reported "
            "Anomalib AUROC may differ because source-range normalization clips "
            "shifted scores to [0,1], creating ties."
        ),
        "shifts": shifts,
    }
    output = args.output or args.run_dir / "score-consistency-audit.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
