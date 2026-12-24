#!/usr/bin/env python3
"""Generate the raw-versus-reported score-space audit figure.

(a) Raw-score image AUROC (the calibration input) against the benchmark AUROC
reported after Anomalib's source-range normalisation and [0, 1] clipping, for
every target-shift run. (b) Reported minus raw AUROC per named condition: the
marker is the across-seed mean and the bar spans the seeds.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from paper_plot_style import (
    CATEGORY_LABELS,
    DETECTOR_COLORS,
    DETECTOR_MARKERS,
    INK,
    INK_MUTED,
    INK_SECONDARY,
    SHIFT_NAMES,
    TEXT_WIDTH_IN,
    save_figure,
)


DETECTORS = ("EfficientAD-S", "PatchCore")
CATEGORIES = ("metal_parts", "pcb", "piled_bags")
OFFSETS = {"EfficientAD-S": -0.14, "PatchCore": 0.14}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent)
    return parser.parse_args()


def detector_name(run_id: str) -> str:
    if run_id.startswith("efficientad-"):
        return "EfficientAD-S"
    if run_id.startswith("patchcore-"):
        return "PatchCore"
    raise ValueError(f"Unknown detector run: {run_id}")


def category_name(run_id: str) -> str:
    for category in CATEGORIES:
        if category in run_id:
            return category
    raise ValueError(f"Unknown category run: {run_id}")


def load_rows(root: Path) -> list[dict[str, Any]]:
    rows = []
    paths = sorted(root.glob("*/score-consistency.json"))
    if not paths:
        raise FileNotFoundError(f"No score-consistency audits below {root}")
    for path in paths:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if payload.get("status") != "complete":
            raise ValueError(f"Incomplete score audit: {path}")
        run_id = str(payload["run_id"])
        for shift in payload["shifts"]:
            if int(shift["shift"]) == 0:
                continue
            rows.append(
                {
                    "detector": detector_name(run_id),
                    "category": category_name(run_id),
                    **shift,
                }
            )
    return rows


def main() -> int:
    args = parse_args()
    rows = load_rows(args.root)

    fig, (scatter_ax, delta_ax) = plt.subplots(
        1,
        2,
        figsize=(TEXT_WIDTH_IN, 2.75),
        gridspec_kw={"width_ratios": (1.0, 1.25), "wspace": 0.62},
    )

    for detector in DETECTORS:
        group = [row for row in rows if row["detector"] == detector]
        scatter_ax.scatter(
            [100.0 * float(row["captured_auroc"]) for row in group],
            [100.0 * float(row["reported_image_auroc"]) for row in group],
            marker=DETECTOR_MARKERS[detector],
            s=16,
            color=DETECTOR_COLORS[detector],
            edgecolor="white",
            linewidth=0.45,
            zorder=3,
        )
    scatter_ax.plot([15, 102], [15, 102], color=INK_MUTED, linewidth=0.7, linestyle=(0, (3, 2)), zorder=1)
    scatter_ax.set_xlim(15, 102)
    scatter_ax.set_ylim(15, 102)
    scatter_ax.set_aspect("equal", adjustable="box")
    scatter_ax.set_anchor("N")
    scatter_ax.set_xticks([25, 50, 75, 100])
    scatter_ax.set_yticks([25, 50, 75, 100])
    scatter_ax.set_xlabel("Raw-score image AUROC (%)")
    scatter_ax.set_ylabel("Reported image AUROC (%)")
    scatter_ax.set_title("(a) Every target-shift run", loc="left", fontsize=7.5, color=INK, pad=3)

    # The run whose reported AUROC is exactly 50% while its raw AUROC is far below:
    # every target score saturates at the clipping bound and ties.
    tied = min(
        (row for row in rows if abs(float(row["reported_image_auroc"]) - 0.5) < 1e-9),
        key=lambda row: float(row["captured_auroc"]),
        default=None,
    )
    if tied is not None:
        scatter_ax.annotate(
            "saturated scores\ntie at the clip\nbound: about 50%",
            xy=(100.0 * float(tied["captured_auroc"]), 50.0),
            xytext=(16.5, 64.5),
            fontsize=7.0,
            color=INK_SECONDARY,
            linespacing=1.0,
            arrowprops={"arrowstyle": "-", "color": INK_MUTED, "linewidth": 0.6},
        )
    minimum_rho = min(float(row["spearman_rho"]) for row in rows)
    mismatches = sum(
        int(row["captured_only_count"]) + int(row["exported_only_count"]) + int(row["label_mismatch_count"])
        for row in rows
    )
    scatter_ax.text(
        17,
        99,
        f"capture vs re-export:\nmin Spearman {minimum_rho:.6f}\npath/label mismatches {mismatches}",
        ha="left",
        va="top",
        fontsize=7.0,
        color=INK_SECONDARY,
        linespacing=1.05,
    )

    labels, positions, y = [], [], 0.0
    category_spans = []
    for category in CATEGORIES:
        start = y
        for shift in range(1, len(SHIFT_NAMES[category])):
            labels.append(SHIFT_NAMES[category][shift])
            positions.append(y)
            for detector in DETECTORS:
                deltas = [
                    100.0 * (float(row["reported_image_auroc"]) - float(row["captured_auroc"]))
                    for row in rows
                    if row["detector"] == detector and row["category"] == category and int(row["shift"]) == shift
                ]
                if not deltas:
                    continue
                yy = y + OFFSETS[detector]
                color = DETECTOR_COLORS[detector]
                delta_ax.plot([min(deltas), max(deltas)], [yy, yy], color=color, linewidth=1.0,
                              alpha=0.55, solid_capstyle="round", zorder=2)
                delta_ax.scatter(mean(deltas), yy, marker=DETECTOR_MARKERS[detector], s=14,
                                 color=color, edgecolor="white", linewidth=0.45, zorder=3)
            y += 1.0
        category_spans.append((category, start, y - 1.0))
        y += 0.6
    delta_ax.axvline(0, color=INK_MUTED, linewidth=0.7, zorder=1)
    delta_ax.set_yticks(positions, labels, fontsize=7.0)
    delta_ax.set_ylim(y - 0.4, -0.7)
    delta_ax.yaxis.grid(False)
    delta_ax.tick_params(axis="y", length=0)
    delta_ax.spines["left"].set_visible(False)
    delta_ax.set_xlabel("Reported minus raw AUROC (pp)")
    delta_ax.set_title("(b) Per named condition", loc="left", fontsize=7.5, color=INK, pad=3)
    for category, start, stop in category_spans:
        delta_ax.text(
            1.02, (start + stop) / 2, CATEGORY_LABELS[category],
            transform=delta_ax.get_yaxis_transform(), ha="left", va="center",
            rotation=90, fontsize=7.0, color=INK_SECONDARY,
        )
        delta_ax.axhline(stop + 0.8, color="#E6E6E6", linewidth=0.5, zorder=0)

    handles = [
        Line2D([], [], linestyle="none", marker=DETECTOR_MARKERS[d], markersize=4,
               color=DETECTOR_COLORS[d], markeredgecolor="white", markeredgewidth=0.45, label=d)
        for d in DETECTORS
    ] + [Line2D([], [], color=INK_MUTED, linewidth=0.7, linestyle=(0, (3, 2)), label="Reported = raw")]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.95), ncol=3)

    outputs = save_figure(fig, "fig3_score_space_audit", args.output_dir)
    plt.close(fig)
    for output in outputs:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
