#!/usr/bin/env python3
"""Generate the review-burden and failure-reason paper figure."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
import numpy as np

from paper_plot_style import (
    CATEGORY_LABELS,
    COLORS,
    INK,
    INK_SECONDARY,
    TEXT_WIDTH_IN,
    panel_label,
    save_figure,
)


DETECTORS = ("EfficientAD-S", "PatchCore")
CATEGORIES = ("metal_parts", "pcb", "piled_bags")
# Stack order keeps the light-grey "multiple" segment away from the purple one
# (adjacent colour-vision separation was validated in this order).
COMPONENTS = (
    ("automatic", "Automatic", COLORS["automatic"]),
    ("multiple", "Several reasons", COLORS["multiple"]),
    ("resolution_only", "Resolution only", COLORS["resolution_only"]),
    ("ess_only", "ESS only", COLORS["ess_only"]),
    ("support_only", "Support only", COLORS["support_only"]),
)
MARGINAL_REASONS = (
    ("resolution", "Finite resolution", "s", COLORS["resolution"]),
    ("ess", "Global ESS", "o", COLORS["ess"]),
    ("local_support", "Local support", "^", COLORS["local_support"]),
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent)
    return parser.parse_args()


def load_groups(path: Path) -> dict[tuple[str, str], dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("status") != "complete":
        raise ValueError(f"Incomplete analysis artifact: {path}")
    indexed = {
        (item["detector"], item["category"]): item
        for item in payload["group_summaries"]
    }
    missing = [
        (detector, category)
        for detector in DETECTORS
        for category in CATEGORIES
        if (detector, category) not in indexed
    ]
    if missing:
        raise ValueError(f"Missing detector/category summaries: {missing}")
    return indexed


def exclusive_shares(group: dict[str, Any]) -> tuple[dict[str, float], int, int]:
    """Percent of target images per mutually exclusive outcome."""
    all_images = group["review_reason_breakdown"]["strata"]["all"]
    denominator = int(all_images["denominator"])
    exclusive = all_images["exclusive"]
    counts = {
        "automatic": int(exclusive["none"]["count"]),
        "resolution_only": int(exclusive["resolution_only"]["count"]),
        "ess_only": int(exclusive["ess_only"]["count"]),
        "support_only": int(exclusive["local_support_only"]["count"]),
    }
    counts["multiple"] = denominator - sum(counts.values())
    if counts["multiple"] < 0:
        raise ValueError("Exclusive review components do not partition the group.")
    shares = {name: 100.0 * count / denominator for name, count in counts.items()}
    return shares, counts["automatic"], denominator


def main() -> int:
    args = parse_args()
    groups = load_groups(args.input)
    rows = [(detector, category) for detector in DETECTORS for category in CATEGORIES]
    # Two detector blocks separated by a gap row.
    y_positions = np.asarray([0, 1, 2, 3.6, 4.6, 5.6])

    fig, (comp_ax, count_ax, marg_ax) = plt.subplots(
        1,
        3,
        figsize=(TEXT_WIDTH_IN, 2.35),
        sharey=True,
        gridspec_kw={"width_ratios": (1.6, 0.30, 1.0), "wspace": 0.06},
    )

    totals = []
    left = np.zeros(len(rows))
    shares = [exclusive_shares(groups[row]) for row in rows]
    for key, label, color in COMPONENTS:
        values = np.asarray([item[0][key] for item in shares])
        comp_ax.barh(
            y_positions,
            values,
            left=left,
            height=0.66,
            color=color,
            edgecolor="white",
            linewidth=0.8,
            label=label,
        )
        left += values
    if not np.allclose(left, 100.0):
        raise RuntimeError("Stacked review components do not sum to 100 percent.")
    for y, (values, automatic, denominator) in zip(y_positions, shares):
        totals.append(denominator)
        count_ax.text(
            0.5,
            y,
            f"{automatic} / {denominator:,}",
            transform=count_ax.get_yaxis_transform(),
            ha="center",
            va="center",
            fontsize=7,
            color=INK if automatic else INK_SECONDARY,
        )
    count_ax.text(
        0.5,
        -0.72,
        "Automatic\nimages",
        transform=count_ax.get_yaxis_transform(),
        ha="center",
        va="bottom",
        fontsize=7,
        color=INK_SECONDARY,
        linespacing=1.0,
    )
    count_ax.set_xticks([])
    count_ax.grid(False)
    for side in ("left", "bottom"):
        count_ax.spines[side].set_visible(False)
    count_ax.tick_params(axis="y", length=0)

    comp_ax.set_xlim(0, 100)
    comp_ax.set_xticks(np.arange(0, 101, 25))
    comp_ax.set_xlabel("Share of target images (%)")
    comp_ax.set_yticks(y_positions, [CATEGORY_LABELS[c] for _, c in rows])
    comp_ax.invert_yaxis()
    comp_ax.yaxis.grid(False)
    comp_ax.tick_params(axis="y", length=0)
    comp_ax.spines["left"].set_visible(False)
    for detector, y in zip(DETECTORS, (1.0, 4.6)):
        comp_ax.text(
            -0.215,
            y,
            detector,
            transform=comp_ax.get_yaxis_transform(),
            ha="right",
            va="center",
            rotation=90,
            fontsize=7.5,
            fontweight="bold",
            color=INK,
        )
    panel_label(comp_ax, "a", x=-0.25, y=1.16)

    offsets = (-0.2, 0.0, 0.2)
    for offset, (key, label, marker, color) in zip(offsets, MARGINAL_REASONS):
        rates = [
            100.0 * groups[row]["review_reason_breakdown"]["strata"]["all"]["marginal"][key]["rate"]
            for row in rows
        ]
        marg_ax.scatter(
            rates,
            y_positions + offset,
            marker=marker,
            s=18,
            color=color,
            edgecolor="white",
            linewidth=0.6,
            zorder=3,
            label=label,
        )
    for y in y_positions:
        marg_ax.axhline(y, color="#F0F0F0", linewidth=3.2, zorder=1)
    marg_ax.set_xlim(-4, 104)
    marg_ax.set_xticks(np.arange(0, 101, 25))
    marg_ax.set_xlabel("Images failing the check (%)")
    marg_ax.yaxis.grid(False)
    marg_ax.tick_params(axis="y", length=0)
    marg_ax.spines["left"].set_visible(False)
    panel_label(marg_ax, "b", x=-0.02, y=1.16)

    comp_handles = [Patch(facecolor=color, edgecolor="none", label=label) for _, label, color in COMPONENTS]
    comp_ax.legend(
        handles=comp_handles,
        loc="lower left",
        bbox_to_anchor=(-0.01, 1.0),
        ncol=3,
        handlelength=1.0,
        columnspacing=0.8,
    )
    marg_handles = [
        Line2D([], [], linestyle="none", marker=marker, markersize=4.2, color=color,
               markeredgecolor="white", markeredgewidth=0.5, label=label)
        for _, label, marker, color in MARGINAL_REASONS
    ]
    marg_ax.legend(
        handles=marg_handles,
        loc="lower left",
        bbox_to_anchor=(-0.02, 1.0),
        ncol=2,
        handletextpad=0.2,
        columnspacing=0.8,
    )

    outputs = save_figure(fig, "fig5_review_failure_map", args.output_dir)
    plt.close(fig)
    for output in outputs:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
