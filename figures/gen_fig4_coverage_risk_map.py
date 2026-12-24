#!/usr/bin/env python3
"""Generate the fixed-operating-point coverage and risk heatmaps."""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np

from paper_plot_style import save_figure


GROUPS = (
    ("EfficientAD-S", "metal_parts"),
    ("EfficientAD-S", "pcb"),
    ("EfficientAD-S", "piled_bags"),
    ("PatchCore", "metal_parts"),
    ("PatchCore", "pcb"),
    ("PatchCore", "piled_bags"),
)
GROUP_LABELS = ("Metal", "PCB", "Bags", "Metal", "PCB", "Bags")
METHODS = (
    ("ordinary_conformal_matched_resolution", "Ordinary det."),
    ("weighted_conformal_matched_resolution", "Weighted det."),
    ("weighted_conformal_ess_support_gate", "Weighted det. + gate"),
    ("weighted_kde_surrogate", "Weighted KDE"),
    ("ordinary_conformal_randomized_monte_carlo", "Ordinary rand."),
    ("weighted_conformal_randomized_monte_carlo", "Weighted rand."),
    ("weighted_randomized_matched_ess_support", "Weighted rand. + gate"),
)
PANELS = (
    ("automatic_coverage", "(a) Automatic coverage", "YlGnBu"),
    ("false_alarm_rate_total_normal", "(b) Population false alarms", "YlOrRd"),
    ("miss_rate_total_anomalous", "(c) Defect escape", "YlOrBr"),
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent)
    return parser.parse_args()


def load_rows(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("artifact_type") != "risk_coverage_rows":
        raise ValueError(f"Unexpected risk-coverage artifact: {path}")
    rows = payload.get("rows", [])
    if not rows:
        raise ValueError(f"No risk-coverage rows found: {path}")
    if any(row.get("analysis_tag") is not None for row in rows):
        raise ValueError("The primary map cannot contain sensitivity-tagged rows.")
    return rows


def metric_matrix(rows: list[dict[str, Any]], metric: str) -> np.ndarray:
    values: dict[tuple[str, str, str], list[float]] = defaultdict(list)
    for row in rows:
        identity = (str(row["detector"]), str(row["category"]), str(row["method"]))
        values[identity].append(100.0 * float(row[metric]))

    matrix = np.full((len(METHODS), len(GROUPS)), np.nan, dtype=float)
    for method_index, (method, _) in enumerate(METHODS):
        for group_index, (detector, category) in enumerate(GROUPS):
            samples = values.get((detector, category, method), [])
            if not samples:
                raise ValueError(
                    f"Missing {metric} rows for {detector}/{category}/{method}."
                )
            matrix[method_index, group_index] = float(np.mean(samples))
    return matrix


def format_rate(value: float) -> str:
    if np.isnan(value):
        return "NA"
    if value == 0.0:
        return "0"
    if value < 0.1:
        return "<0.1"
    return f"{value:.1f}"


def draw_panel(
    ax: plt.Axes,
    matrix: np.ndarray,
    label: str,
    cmap: str,
    show_groups: bool,
) -> Any:
    image = ax.imshow(matrix, aspect="auto", vmin=0.0, vmax=100.0, cmap=cmap)
    ax.set_yticks(
        np.arange(len(METHODS)),
        [method_label for _, method_label in METHODS],
    )
    ax.set_xticks(np.arange(len(GROUPS)))
    ax.set_xticklabels(GROUP_LABELS if show_groups else [])
    ax.tick_params(length=0)
    ax.grid(False)
    ax.axvline(2.5, color="white", linewidth=2.0)
    ax.text(
        -0.01,
        1.105,
        label,
        transform=ax.transAxes,
        ha="left",
        va="bottom",
        weight="bold",
    )
    for row in range(matrix.shape[0]):
        for column in range(matrix.shape[1]):
            value = matrix[row, column]
            ax.text(
                column,
                row,
                format_rate(value),
                ha="center",
                va="center",
                fontsize=7.2,
                color="white" if value >= 58.0 else "#263238",
            )
    return image


def main() -> int:
    args = parse_args()
    rows = load_rows(args.input)
    fig, axes = plt.subplots(3, 1, figsize=(7.25, 6.8), sharex=True)
    fig.subplots_adjust(left=0.24, right=0.91, top=0.93, bottom=0.08, hspace=0.28)

    for panel_index, (metric, label, cmap) in enumerate(PANELS):
        matrix = metric_matrix(rows, metric)
        image = draw_panel(
            axes[panel_index],
            matrix,
            label,
            cmap,
            show_groups=panel_index == len(PANELS) - 1,
        )
        colorbar = fig.colorbar(image, ax=axes[panel_index], fraction=0.025, pad=0.018)
        colorbar.set_ticks((0, 25, 50, 75, 100))
        colorbar.ax.set_title("%", fontsize=8, pad=4)

    axes[0].text(
        1.0,
        1.015,
        "EfficientAD-S",
        transform=axes[0].get_xaxis_transform(),
        ha="center",
        va="bottom",
        fontsize=8.2,
        weight="bold",
    )
    axes[0].text(
        4.0,
        1.015,
        "PatchCore",
        transform=axes[0].get_xaxis_transform(),
        ha="center",
        va="bottom",
        fontsize=8.2,
        weight="bold",
    )
    axes[-1].set_xlabel("Detector and RobustAD category")

    outputs = save_figure(fig, "fig4_coverage_risk_map", args.output_dir)
    plt.close(fig)
    for output in outputs:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
