#!/usr/bin/env python3
"""Generate the gate-parameter sensitivity and risk-coverage frontier figure.

Panels (a)-(e) change one gate parameter at a time from the primary
configuration and show the pooled target-shift outcome over all re-executed
RobustAD runs (both detectors, five seeds): automatic coverage of the
randomized gated route, its defect escape and false-alarm rate, and the
automatic coverage of the deterministic gated route. Panel (f) places every
(configuration x ESS threshold) operating point of the randomized route by
coverage and defect escape, with its Pareto front and the diagonal of
releasing the same share of images without discrimination. Data come from
``scripts/analyze_gate_sensitivity.py``.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from paper_plot_style import (
    COLORS,
    INK,
    INK_MUTED,
    INK_SECONDARY,
    TEXT_WIDTH_IN,
    panel_label,
    save_figure,
)


plt.rcParams.update({"font.size": 8.3, "axes.labelsize": 8.3, "axes.titlesize": 8.3,
                     "xtick.labelsize": 7.8, "ytick.labelsize": 7.8, "legend.fontsize": 7.8})

PANELS = (
    ("neighbors k", "Neighbors $k$", ("k3", "primary", "k10", "k20"), (3, 5, 10, 20), "{:g}"),
    ("support quantile", "Support quantile", ("q090", "primary", "q099"), (0.90, 0.95, 0.99), "{:.2f}"),
    ("PCA components", "PCA components", ("pca8", "pca16", "primary", "pca64"), (8, 16, 32, 64), "{:g}"),
    ("weight-clip upper bound", "Weight-clip upper bound", ("clip5", "clip10", "primary", "clip50"), (5, 10, 20, 50), "{:g}"),
    ("alpha", r"Risk level $\alpha$", ("a0010", "a0025", "primary", "a0100", "a0200"), (0.01, 0.025, 0.05, 0.10, 0.20), "{:g}"),
)
PRIMARY_VALUES = {"neighbors k": 5, "support quantile": 0.95, "PCA components": 32,
                  "weight-clip upper bound": 20, "alpha": 0.05}
SERIES = (
    # (route, metric, label, colour, linestyle, marker, filled)
    ("randomized", "automatic_coverage", "Coverage, randomized", COLORS["gated"], "-", "o", True),
    ("randomized", "miss_rate_total_anomalous", "Defect escape, randomized", INK, (0, (4, 2)), "s", True),
    ("randomized", "false_alarm_rate_total_normal", "False alarms, randomized", INK_MUTED, (0, (1, 1.5)), "^", True),
    ("deterministic", "automatic_coverage", "Coverage, deterministic", COLORS["gated"], (0, (4, 2)), "o", False),
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent)
    return parser.parse_args()


def lookup(payload: dict[str, Any]) -> dict[tuple[str, str], dict[str, Any]]:
    return {
        (row["tag"], row["route"]): row
        for row in payload["one_factor"]
        if row["scope"] == "all"
    }


def main() -> int:
    args = parse_args()
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    if payload.get("artifact_type") != "gate_sensitivity_frontier":
        raise ValueError(f"Unexpected artifact: {args.input}")
    rows = lookup(payload)

    fig, axes = plt.subplots(2, 3, figsize=(TEXT_WIDTH_IN, 4.95),
                             gridspec_kw={"hspace": 0.55, "wspace": 0.34})
    flat = axes.ravel()
    for index, (factor, xlabel, tags, values, fmt) in enumerate(PANELS):
        ax = flat[index]
        positions = list(range(len(values)))
        for route, metric, _, color, linestyle, marker, filled in SERIES:
            ys = [100.0 * rows[(tag, route)][metric] for tag in tags]
            ax.plot(positions, ys, color=color, linestyle=linestyle, linewidth=1.1, zorder=3)
            ax.scatter(positions, ys, s=13, marker=marker, color=color if filled else "white",
                       edgecolor=color, linewidth=0.8, zorder=4)
        primary = values.index(PRIMARY_VALUES[factor])
        ax.axvline(primary, color=INK_MUTED, linewidth=0.7, linestyle=(0, (1, 2)), zorder=1)
        ax.set_xticks(positions, [fmt.format(v) for v in values])
        ax.set_xlabel(xlabel)
        ax.set_ylim(-0.5, 16)
        if index % 3 == 0:
            ax.set_ylabel("Rate (%)")
        panel_label(ax, "abcde"[index])

    # (f) operating points of the randomized route over configurations x ESS thresholds
    ax = flat[5]
    points = [p for p in payload["operating_points"] if p["scope"] == "all" and p["route"] == "randomized"]
    front = payload["pareto_fronts"]["all|randomized"]
    limit = 100.0 * max(p["automatic_coverage"] for p in points) * 1.08
    ax.plot([0, limit], [0, limit], color=INK_MUTED, linewidth=0.7, linestyle=(0, (3, 2)), zorder=1)
    ax.scatter([100.0 * p["automatic_coverage"] for p in points],
               [100.0 * p["miss_rate_total_anomalous"] for p in points],
               s=6, color=COLORS["rule_light"], linewidth=0, zorder=2)
    ax.plot([100.0 * p["automatic_coverage"] for p in front],
            [100.0 * p["miss_rate_total_anomalous"] for p in front],
            color=COLORS["gated"], linewidth=1.1, zorder=3)
    primary = next(p for p in points if p["tag"] == "primary" and abs(p["ess_threshold"] - 0.30) < 1e-9)
    ax.scatter(100.0 * primary["automatic_coverage"], 100.0 * primary["miss_rate_total_anomalous"],
               s=34, color=COLORS["gated"], edgecolor=INK, linewidth=0.7, zorder=5)
    ax.annotate("primary", (100.0 * primary["automatic_coverage"], 100.0 * primary["miss_rate_total_anomalous"]),
                xytext=(6, -10), textcoords="offset points", fontsize=7.8, color=INK_SECONDARY)
    ax.set_xlim(0, limit)
    ax.set_ylim(0, limit)
    ax.set_xlabel("Automatic coverage (%)")
    ax.set_ylabel("Defect escape (%)")
    panel_label(ax, "f")

    handles = [
        Line2D([0], [0], color=color, linestyle=linestyle, linewidth=1.1, marker=marker, markersize=3.6,
               markerfacecolor=color if filled else "white", markeredgecolor=color, label=label)
        for _, _, label, color, linestyle, marker, filled in SERIES
    ] + [
        Line2D([0], [0], color=COLORS["rule_light"], linestyle="none", marker="o", markersize=3,
               label="Operating point (f)"),
        Line2D([0], [0], color=COLORS["gated"], linewidth=1.1, label="Pareto front (f)"),
        Line2D([0], [0], color=INK_MUTED, linewidth=0.7, linestyle=(0, (3, 2)),
               label="Release without threshold (f)"),
    ]
    fig.subplots_adjust(top=0.84)
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=7.8,
               bbox_to_anchor=(0.5, 0.86), handlelength=2.4, columnspacing=1.0)
    for path in save_figure(fig, "fig6_gate_sensitivity", args.output_dir):
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
