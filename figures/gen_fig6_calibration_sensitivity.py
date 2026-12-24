#!/usr/bin/env python3
"""Generate prespecified alpha and weight-clipping sensitivity panels."""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

from paper_plot_style import COLORS, save_figure


METHODS = (
    (
        "ordinary_conformal_matched_resolution",
        "Ordinary deterministic",
        "#6B7280",
        "o",
        "-",
    ),
    (
        "weighted_conformal_matched_resolution",
        "Weighted deterministic",
        COLORS["efficientad"],
        "o",
        "-",
    ),
    (
        "weighted_conformal_randomized_monte_carlo",
        "Weighted randomized",
        COLORS["efficientad"],
        "s",
        "--",
    ),
    (
        "weighted_randomized_matched_ess_support",
        "Weighted randomized + gate",
        COLORS["automatic"],
        "D",
        "-",
    ),
)
METRICS = (
    ("automatic_coverage", "Automatic coverage (%)"),
    ("false_alarm_rate_total_normal", "Population false alarms (%)"),
    ("miss_rate_total_anomalous", "Defect escape (%)"),
)
AXES = (
    ("alpha", r"Risk level $\alpha$", 0.05),
    ("weight_clip_max", "Upper importance-weight clip", 20.0),
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent)
    return parser.parse_args()


def load_curves(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("artifact_type") != "calibration_sensitivity_analysis":
        raise ValueError(f"Unexpected sensitivity artifact: {path}")
    if not payload.get("completeness", {}).get("complete"):
        raise ValueError(f"Incomplete sensitivity grid: {path}")
    return payload["curves"]


def aggregate(
    curves: list[dict[str, Any]],
    axis_name: str,
    method: str,
    metric: str,
) -> tuple[list[float], np.ndarray, np.ndarray, np.ndarray]:
    by_setting: dict[float, list[float]] = defaultdict(list)
    for curve in curves:
        if curve["axis"] != axis_name or curve["method"] != method:
            continue
        for point in curve["points"]:
            by_setting[float(point["setting"])].append(
                100.0 * float(point["metrics"][metric]["mean"])
            )
    if not by_setting:
        raise ValueError(f"Missing curve: {axis_name}/{method}/{metric}")
    settings = sorted(by_setting)
    means = np.asarray([np.mean(by_setting[item]) for item in settings])
    minima = np.asarray([np.min(by_setting[item]) for item in settings])
    maxima = np.asarray([np.max(by_setting[item]) for item in settings])
    return settings, means, minima, maxima


def setting_label(value: float) -> str:
    if value < 1.0:
        return f"{value:g}"
    return f"{value:.0f}"


def main() -> int:
    args = parse_args()
    curves = load_curves(args.input)
    fig, axes = plt.subplots(2, 3, figsize=(7.25, 4.75), sharey=True)
    fig.subplots_adjust(left=0.09, right=0.985, top=0.86, bottom=0.12, hspace=0.45, wspace=0.26)

    panel_index = 0
    for row_index, (axis_name, x_label, primary_setting) in enumerate(AXES):
        for column_index, (metric, y_label) in enumerate(METRICS):
            ax = axes[row_index, column_index]
            primary_position = None
            for method, _, color, marker, linestyle in METHODS:
                settings, means, minima, maxima = aggregate(
                    curves,
                    axis_name,
                    method,
                    metric,
                )
                x = np.arange(len(settings), dtype=float)
                ax.fill_between(x, minima, maxima, color=color, alpha=0.08, linewidth=0)
                ax.plot(
                    x,
                    means,
                    color=color,
                    marker=marker,
                    linestyle=linestyle,
                    markerfacecolor="white" if linestyle == "--" else color,
                    markeredgecolor="white" if linestyle != "--" else color,
                    markeredgewidth=0.7,
                )
                if primary_position is None:
                    for position, setting in enumerate(settings):
                        if np.isclose(setting, primary_setting):
                            primary_position = position
                            break
                ax.set_xticks(x, [setting_label(item) for item in settings])
            if primary_position is None:
                raise ValueError(f"Primary setting absent for {axis_name}: {primary_setting}")
            ax.axvline(primary_position, color="#263238", linestyle=":", linewidth=1.0)
            ax.set_ylim(-3.0, 103.0)
            ax.set_xlabel(x_label)
            if column_index == 0:
                ax.set_ylabel("Rate (%)")
            ax.text(
                -0.17,
                1.05,
                f"({chr(ord('a') + panel_index)})",
                transform=ax.transAxes,
                ha="left",
                va="bottom",
                weight="bold",
            )
            ax.text(
                0.5,
                1.05,
                y_label,
                transform=ax.transAxes,
                ha="center",
                va="bottom",
                fontsize=8.2,
            )
            panel_index += 1

    legend = [
        Line2D(
            [0],
            [0],
            color=color,
            marker=marker,
            linestyle=linestyle,
            markerfacecolor="white" if linestyle == "--" else color,
            label=label,
        )
        for _, label, color, marker, linestyle in METHODS
    ]
    fig.legend(
        handles=legend,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.99),
        ncol=2,
        columnspacing=1.3,
        handletextpad=0.5,
    )

    outputs = save_figure(fig, "fig6_calibration_sensitivity", args.output_dir)
    plt.close(fig)
    for output in outputs:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
