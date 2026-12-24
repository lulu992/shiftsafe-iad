#!/usr/bin/env python3
"""Generate the coverage-versus-error operating-point figure.

Every decision rule is placed by its automatic coverage (x) against defect
escape (top row) and population false alarms (bottom row). The two gated routes
are drawn as paths over the global ESS-ratio threshold, rebuilt exactly from the
stored primary results by ``scripts/analyze_ess_threshold_sweep.py``; the primary
threshold of 0.30 is emphasised. The dashed diagonal in the escape row is the
error of releasing the automatic share without any discrimination.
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
    COLORS,
    INK,
    INK_MUTED,
    INK_SECONDARY,
    TEXT_WIDTH_IN,
    save_figure,
)


plt.rcParams.update({"font.size": 8.3, "axes.labelsize": 8.3, "axes.titlesize": 8.3,
                     "xtick.labelsize": 7.8, "ytick.labelsize": 7.8, "legend.fontsize": 7.8})
ANNOTATION = 7.8
ZOOM = 7.0  # extent (percent) of the low-coverage insets

POINT_RULES = (
    ("ordinary_conformal_matched_resolution", "Ordinary, deterministic", "o", COLORS["rule_dark"], False),
    ("weighted_conformal_matched_resolution", "Weighted, deterministic", "o", COLORS["rule_dark"], True),
    ("weighted_kde_surrogate", "Weighted KDE (nonconformal)", "D", COLORS["rule_mid"], True),
    ("ordinary_conformal_randomized_monte_carlo", "Ordinary, randomized", "^", COLORS["ungated_randomized"], False),
    ("weighted_conformal_randomized_monte_carlo", "Weighted, randomized", "^", COLORS["ungated_randomized"], True),
)
GATED_ROUTES = (
    ("deterministic", "Weighted, deterministic + gates", False),
    ("randomized", "Weighted, randomized + gates", True),
)
PRIMARY_THRESHOLD = 0.30
COLUMNS = (
    ("EfficientAD-S, metal parts", (("EfficientAD-S", "metal_parts"),)),
    ("PatchCore, metal parts", (("PatchCore", "metal_parts"),)),
    (
        "PCB, piled bags; both detectors",
        tuple((d, c) for d in ("EfficientAD-S", "PatchCore") for c in ("pcb", "piled_bags")),
    ),
)
METRICS = (
    ("miss_rate_total_anomalous", "Defect escape (%)"),
    ("false_alarm_rate_total_normal", "False alarms (%)"),
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=Path, required=True)
    parser.add_argument("--ess-sweep", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent)
    return parser.parse_args()


def rule_points(path: Path) -> dict[tuple[str, str, str], dict[str, float]]:
    """Seed-averaged operating point of each rule (shifts macro-averaged per seed)."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("artifact_type") != "risk_coverage_rows":
        raise ValueError(f"Unexpected risk-coverage artifact: {path}")
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in payload["rows"]:
        if row.get("analysis_tag") is None:
            grouped[(row["detector"], row["category"], row["method"])].append(row)
    return {
        key: {
            metric: 100.0 * mean(float(row[metric]) for row in group)
            for metric in ("automatic_coverage", *(m for m, _ in METRICS))
        }
        for key, group in grouped.items()
    }


def gated_paths(path: Path) -> dict[tuple[str, str, str], list[tuple[float, dict[str, float]]]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("artifact_type") != "ess_threshold_sweep":
        raise ValueError(f"Unexpected ESS sweep artifact: {path}")
    paths: dict[tuple[str, str, str], list[tuple[float, dict[str, float]]]] = defaultdict(list)
    for group in payload["groups"]:
        values = {
            metric: 100.0 * float(group["metrics"][metric]["mean"])
            for metric in ("automatic_coverage", *(m for m, _ in METRICS))
        }
        paths[(group["detector"], group["category"], group["route"])].append(
            (float(group["threshold"]), values)
        )
    return {key: sorted(items) for key, items in paths.items()}


def main() -> int:
    args = parse_args()
    points = rule_points(args.rows)
    paths = gated_paths(args.ess_sweep)

    fig, axes = plt.subplots(
        2,
        3,
        figsize=(TEXT_WIDTH_IN, 4.6),
        sharex=True,
        sharey="row",
        gridspec_kw={"hspace": 0.16, "wspace": 0.10},
    )
    letters = iter("abcdef")
    for row, (metric, ylabel) in enumerate(METRICS):
        for col, (title, groups) in enumerate(COLUMNS):
            ax = axes[row, col]
            if metric == "miss_rate_total_anomalous":
                ax.plot([0, 100], [0, 100], color=INK_MUTED, linewidth=0.7, linestyle=(0, (3, 2)), zorder=1)
            for detector, category in groups:
                for route, _, filled in GATED_ROUTES:
                    series = paths[(detector, category, route)]
                    xs = [v["automatic_coverage"] for _, v in series]
                    ys = [v[metric] for _, v in series]
                    ax.plot(xs, ys, color=COLORS["gated"], linewidth=1.0, zorder=3)
                    ax.scatter(
                        xs, ys, s=7, color=COLORS["gated"] if filled else "white",
                        edgecolor=COLORS["gated"], linewidth=0.6, zorder=4,
                    )
                    primary = [v for t, v in series if abs(t - PRIMARY_THRESHOLD) < 1e-9][0]
                    ax.scatter(
                        primary["automatic_coverage"], primary[metric], s=34,
                        color=COLORS["gated"] if filled else "white",
                        edgecolor=INK, linewidth=0.7, zorder=5,
                    )
                for method, _, marker, color, filled in POINT_RULES:
                    value = points[(detector, category, method)]
                    ax.scatter(
                        value["automatic_coverage"], value[metric], s=26, marker=marker,
                        color=color if filled else "white", edgecolor=color,
                        linewidth=0.8, zorder=4,
                    )
            ax.set_xlim(-4, 104)
            ax.set_ylim(-4, 104)
            ax.set_xticks([0, 25, 50, 75, 100])
            ax.set_yticks([0, 25, 50, 75, 100])
            letter = next(letters)
            heading = f"({letter}) {title}" if row == 0 else f"({letter})"
            ax.set_title(heading, loc="left", fontsize=8.3, color=INK, pad=3)
            if row == 1:
                ax.set_xlabel("Automatic coverage (%)")
            if col == 0:
                ax.set_ylabel(ylabel)

    efficientad = paths[("EfficientAD-S", "metal_parts", "randomized")]
    primary = [v for t, v in efficientad if abs(t - PRIMARY_THRESHOLD) < 1e-9][0]
    start = efficientad[0][1]
    axes[0, 0].annotate(
        "primary ESS gate",
        xy=(primary["automatic_coverage"], primary["miss_rate_total_anomalous"]),
        xytext=(48, 10), fontsize=ANNOTATION, color=INK_SECONDARY,
        arrowprops={"arrowstyle": "-", "color": INK_MUTED, "linewidth": 0.6},
    )
    axes[0, 0].annotate(
        "no ESS gate",
        xy=(start["automatic_coverage"], start["miss_rate_total_anomalous"]),
        xytext=(60, 30), fontsize=ANNOTATION, color=INK_SECONDARY,
        arrowprops={"arrowstyle": "-", "color": INK_MUTED, "linewidth": 0.6},
    )
    for ax in axes[0]:
        ax.text(
            80, 64, "release without\ndiscrimination", ha="center", va="center",
            fontsize=ANNOTATION - 0.4, color=INK_MUTED, rotation=45, rotation_mode="anchor",
            transform_rotates_text=True,
        )
    axes[1, 2].annotate(
        "full review", xy=(0, 0), xytext=(14, 18), fontsize=ANNOTATION, color=INK_SECONDARY,
        arrowprops={"arrowstyle": "-", "color": INK_MUTED, "linewidth": 0.6},
    )

    handles = [
        Line2D([], [], color=COLORS["gated"], linewidth=1.0, marker="o", markersize=3.2,
               markerfacecolor="white" if not filled else COLORS["gated"],
               markeredgecolor=COLORS["gated"], label=label)
        for _, label, filled in GATED_ROUTES
    ] + [
        Line2D([], [], linestyle="none", marker=marker, markersize=4.2,
               markerfacecolor=color if filled else "white", markeredgecolor=color,
               markeredgewidth=0.8, label=label)
        for _, label, marker, color, filled in POINT_RULES
    ]
    # Insets: the deterministic routes sit in the low-coverage corner of (a) and (b).
    for col in (0, 1):
        detector, category = COLUMNS[col][1][0]
        inset = axes[0, col].inset_axes((0.09, 0.44, 0.36, 0.36))
        inset.plot([0, ZOOM], [0, ZOOM], color=INK_MUTED, linewidth=0.6, linestyle=(0, (3, 2)), zorder=1)
        series = paths[(detector, category, "deterministic")]
        xs = [v["automatic_coverage"] for _, v in series]
        ys = [v["miss_rate_total_anomalous"] for _, v in series]
        inset.plot(xs, ys, color=COLORS["gated"], linewidth=0.9, zorder=3)
        inset.scatter(xs, ys, s=6, color="white", edgecolor=COLORS["gated"], linewidth=0.6, zorder=4)
        primary = [v for t, v in series if abs(t - PRIMARY_THRESHOLD) < 1e-9][0]
        inset.scatter(primary["automatic_coverage"], primary["miss_rate_total_anomalous"], s=26,
                      color="white", edgecolor=INK, linewidth=0.7, zorder=5)
        for method, _, marker, color, filled in POINT_RULES[:2]:
            value = points[(detector, category, method)]
            inset.scatter(value["automatic_coverage"], value["miss_rate_total_anomalous"], s=20,
                          marker=marker, color=color if filled else "white", edgecolor=color,
                          linewidth=0.8, zorder=4)
        inset.set_xlim(-0.4, ZOOM)
        inset.set_ylim(-0.4, ZOOM)
        inset.set_xticks([0, 3, 6])
        inset.set_yticks([0, 3, 6])
        inset.tick_params(labelsize=6.8, length=1.5, pad=1)
        inset.grid(False)
        for spine in inset.spines.values():
            spine.set_visible(True)
            spine.set_linewidth(0.5)
            spine.set_color(INK_MUTED)

    fig.subplots_adjust(top=0.83)
    fig.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.85),
        ncol=3,
        handlelength=1.6,
        columnspacing=1.1,
    )

    outputs = save_figure(fig, "fig4_operating_points", args.output_dir)
    plt.close(fig)
    for output in outputs:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
