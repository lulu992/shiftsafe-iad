#!/usr/bin/env python3
"""Generate the detector-robustness figure: image AUROC per named condition.

One panel per RobustAD category. Each row is the source condition, a named
target shift, or the target mean; markers are the across-seed mean of the
benchmark-reported image AUROC and the horizontal bar spans the seeds.
"""

from __future__ import annotations

import argparse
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
    SHIFT_NAMES,
    TEXT_WIDTH_IN,
    save_figure,
)


DETECTORS = ("EfficientAD-S", "PatchCore")
CATEGORIES = ("metal_parts", "pcb", "piled_bags")
OFFSETS = {"EfficientAD-S": -0.13, "PatchCore": 0.13}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent)
    return parser.parse_args()


def load_runs(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("artifact_type") != "repeated_experiment_analysis":
        raise ValueError(f"Unexpected analysis artifact: {path}")
    if not payload.get("detector_runs"):
        raise ValueError(f"Detector results are absent: {path}")
    return payload["detector_runs"]


def condition_values(runs: list[dict[str, Any]], detector: str, category: str) -> list[list[float]]:
    """Per-row AUROC values across seeds: source, each named shift, target mean."""
    selected = [run for run in runs if run["detector"] == detector and run["category"] == category]
    if not selected:
        raise ValueError(f"No runs for {detector}/{category}")
    shifts = sorted(int(shift) for shift in selected[0]["target_by_shift"])
    rows = [[100.0 * float(run["source_image_auroc"]) for run in selected]]
    for shift in shifts:
        rows.append([100.0 * float(run["target_by_shift"][str(shift)]) for run in selected])
    rows.append([100.0 * float(run["target_mean_image_auroc"]) for run in selected])
    return rows


def main() -> int:
    args = parse_args()
    runs = load_runs(args.input)
    max_rows = max(len(SHIFT_NAMES[category]) + 1 for category in CATEGORIES)

    fig, axes = plt.subplots(
        1,
        len(CATEGORIES),
        figsize=(TEXT_WIDTH_IN, 2.45),
        gridspec_kw={"wspace": 0.62},
    )
    for ax, category, letter in zip(axes, CATEGORIES, "abc"):
        shift_count = len(SHIFT_NAMES[category]) - 1
        labels = ["Source"] + [SHIFT_NAMES[category][s] for s in range(1, shift_count + 1)] + ["Target mean"]
        positions = list(range(shift_count + 1)) + [max_rows - 0.5]
        ax.axvline(50, color=INK_MUTED, linewidth=0.7, linestyle=(0, (3, 2)), zorder=1)
        ax.axhspan(positions[-1] - 0.5, positions[-1] + 0.5, color="#F2F2F2", zorder=0, linewidth=0)
        for detector in DETECTORS:
            rows = condition_values(runs, detector, category)
            if len(rows) != len(positions):
                raise ValueError(f"Unexpected shift count for {detector}/{category}")
            color = DETECTOR_COLORS[detector]
            for y, values in zip(positions, rows):
                yy = y + OFFSETS[detector]
                ax.plot([min(values), max(values)], [yy, yy], color=color, linewidth=1.0,
                        alpha=0.55, solid_capstyle="round", zorder=2)
                ax.scatter(mean(values), yy, marker=DETECTOR_MARKERS[detector], s=17,
                           color=color, edgecolor="white", linewidth=0.5, zorder=3)
        ax.set_yticks(positions, labels)
        ax.set_ylim(max_rows + 0.1, -0.7)
        ax.set_xlim(20, 103)
        ax.set_xticks([25, 50, 75, 100])
        ax.yaxis.grid(False)
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
        ax.set_xlabel("Image AUROC (%)")
        ax.set_title(f"({letter}) {CATEGORY_LABELS[category]}", loc="left", fontsize=7.5, color=INK, pad=3)

    handles = [
        Line2D([], [], color=DETECTOR_COLORS[d], marker=DETECTOR_MARKERS[d], markersize=4,
               markeredgecolor="white", markeredgewidth=0.5, linewidth=1.0, label=d)
        for d in DETECTORS
    ] + [Line2D([], [], color=INK_MUTED, linewidth=0.7, linestyle=(0, (3, 2)), label="Chance (50%)")]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.94), ncol=3)

    outputs = save_figure(fig, "fig2_detector_robustness", args.output_dir)
    plt.close(fig)
    for output in outputs:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
