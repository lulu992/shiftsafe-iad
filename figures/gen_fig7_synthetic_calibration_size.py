#!/usr/bin/env python3
"""Generate the controlled synthetic calibration-size figure.

Data come from ``scripts/analyze_synthetic_calibration_size.py``: source and
target feature distributions with a known density ratio, calibration sizes
from 20 to 20,000, and the three gates of the protocol. Lines are means over
replicates; colour encodes the overlap of the two distributions (Bayes
domain-classifier AUROC), and the partial-support scenario has its own hue.

(a) share of target queries with a finite weighted threshold under the
    protocol's estimated, clipped weights, observed (solid) and predicted by
    equation (7) from the 36-image pilot (dashed);
(b) the same under the true, unclipped density ratio, observed (solid) and
    predicted from the population weight distribution (dashed);
(c) strict-route automatic coverage under the protocol's weights (solid) and
    the share of queries inside the support envelope (dotted);
(d) calibration ESS ratio under the protocol's weights (solid) and the true
    ratio (dashed), with the 0.30 gate;
(e), (f) false-alarm rate among target-normal queries whose weighted threshold
    is finite, protocol weights and true ratio, with the nominal 5% level; drawn
    only where at least 2% of the queries have a finite threshold.
Dotted verticals mark the 36 calibration images of a RobustAD run and the
clip-cap requirement of 7,600.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, NullFormatter

from paper_plot_style import COLORS, INK, INK_MUTED, INK_SECONDARY, TEXT_WIDTH_IN, save_figure

# Ordinal blue ramp (validated with the dataviz palette validator, --ordinal,
# light surface) for increasing source-target separation; the partial-support
# scenario takes the local-support hue used for that review reason elsewhere.
SCENARIOS = (
    ("delta=0.5", "#86b6ef"),
    ("delta=1", "#4f93e6"),
    ("delta=2", "#256abf"),
    ("delta=3", "#184f95"),
    ("delta=6", "#0d366b"),
    ("partial", COLORS["local_support"]),
)
plt.rcParams.update({"font.size": 8.3, "axes.labelsize": 8.3, "axes.titlesize": 8.3,
                     "xtick.labelsize": 7.8, "ytick.labelsize": 7.8, "legend.fontsize": 7.8})
MARKERS = {"delta=0.5": "o", "delta=1": "s", "delta=2": "^", "delta=3": "D", "delta=6": "v", "partial": "P"}
PROTOCOL, TRUE = "estimated", "oracle"
GUIDE = dict(color=INK_MUTED, linewidth=0.7, linestyle=(0, (1, 2)), zorder=1)
DASHED = (0, (3.5, 2))
DOTTED = (0, (1, 1.4))
# A false-alarm rate is drawn only where at least this share of the queries has
# a finite threshold; below it the rate rests on a handful of images.
MIN_FINITE = 0.02


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent)
    return parser.parse_args()


def series(payload: dict[str, Any], scenario: str, mode: str) -> list[dict[str, Any]]:
    rows = [c for c in payload["cells"] if c["scenario"] == scenario and c["mode"] == mode]
    return sorted(rows, key=lambda c: c["n"])


def mean(cell: dict[str, Any], metric: str) -> float | None:
    value = cell[metric]["mean"]
    return None if value is None else 100.0 * value if metric != "ess_ratio" else value


def plot_metric(ax, cells, metric, color, linestyle="-", marker=True, min_finite=0.0, shape="o"):
    xs, ys = [], []
    for c in cells:
        if c["finite_share"]["mean"] < min_finite:
            continue
        if metric == "population":
            y = c["population_predicted_finite_share"]
            y = None if y is None else 100.0 * y
        else:
            y = mean(c, metric)
        if y is not None:
            xs.append(c["n"])
            ys.append(y)
    ax.plot(xs, ys, color=color, linestyle=linestyle, linewidth=1.1 if linestyle == "-" else 0.9, zorder=3)
    if marker:
        ax.scatter(xs, ys, s=11, marker=shape, color=color, edgecolor="white", linewidth=0.3, zorder=4)


def label_for(payload: dict[str, Any], scenario: str) -> str:
    auc = payload["population"][scenario]["bayes_domain_auc"]
    if scenario == "partial":
        return f"Partial support, 30% novel (AUROC {auc:.2f})"
    delta = scenario.split("=")[1]
    return rf"$\delta={delta}$ (AUROC {auc:.2f})" if auc < 0.995 else rf"$\delta={delta}$ (AUROC $>$0.99)"


def style_n_axis(ax, ns):
    ax.set_xscale("log")
    ax.set_xlim(ns[0] * 0.85, ns[-1] * 1.2)
    ax.xaxis.set_major_locator(FixedLocator([36, 300, 2500, 20000]))
    ax.set_xticklabels(["36", "300", "2,500", "20,000"])
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xlabel("Calibration images $n$")
    ax.axvline(36, **GUIDE)
    ax.axvline(7600, **GUIDE)


def main() -> int:
    args = parse_args()
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    ns = list(payload["config"]["n_grid"])
    fig, axes = plt.subplots(2, 3, figsize=(TEXT_WIDTH_IN, 5.15),
                             gridspec_kw={"hspace": 0.52, "wspace": 0.36})
    a, b, c, d, e, f = axes.ravel()

    for scenario, color in SCENARIOS:
        protocol = series(payload, scenario, PROTOCOL)
        true = series(payload, scenario, TRUE)
        m = MARKERS[scenario]
        plot_metric(a, protocol, "finite_share", color, shape=m)
        plot_metric(a, protocol, "pilot_predicted_finite_share", color, DASHED, marker=False)
        plot_metric(b, true, "finite_share", color, shape=m)
        plot_metric(b, true, "population", color, DASHED, marker=False)
        plot_metric(c, protocol, "strict_share", color, shape=m)
        plot_metric(c, protocol, "support_share", color, DOTTED, marker=False)
        plot_metric(d, protocol, "ess_ratio", color, shape=m)
        plot_metric(d, true, "ess_ratio", color, DASHED, marker=False)
        plot_metric(e, protocol, "far_finite", color, min_finite=MIN_FINITE, shape=m)
        plot_metric(f, true, "far_finite", color, min_finite=MIN_FINITE, shape=m)

    titles = {
        a: "Finite threshold, protocol",
        b: "Finite threshold, true ratio",
        c: "Strict route, protocol",
        d: "Calibration ESS ratio",
        e: "False alarms, protocol",
        f: "False alarms, true ratio",
    }
    for ax, label in zip((a, b, c, d, e, f), "abcdef"):
        style_n_axis(ax, ns)
        ax.set_title(f"({label}) {titles[ax]}", fontsize=8.3, color=INK, pad=4, loc="left")
    for ax in (a, b, c):
        ax.set_ylim(-3, 103)
        ax.set_ylabel("Target queries (%)" if ax is a else None)
    d.set_ylim(0, 1.02)
    d.set_ylabel("ESS / $n$")
    d.axhline(0.30, color=INK_SECONDARY, linewidth=0.8, linestyle=(0, (4, 2)), zorder=2)
    for ax in (e, f):
        ax.set_ylim(-2, 82)
        ax.axhline(5.0, color=INK_SECONDARY, linewidth=0.8, linestyle=(0, (4, 2)), zorder=2)
    e.set_ylabel("Flagged normal queries (%)")

    handles = [Line2D([0], [0], color=color, linewidth=1.1, marker=MARKERS[s], markersize=3.6,
                      markeredgecolor="white", markeredgewidth=0.3, label=label_for(payload, s))
               for s, color in SCENARIOS]
    handles += [
        Line2D([0], [0], color=INK, linewidth=1.1, label="Observed"),
        Line2D([0], [0], color=INK, linewidth=0.9, linestyle=DASHED, label="Predicted (a, b); true ratio (d)"),
        Line2D([0], [0], color=INK, linewidth=0.9, linestyle=DOTTED, label="Support gate pass (c)"),
    ]
    fig.subplots_adjust(top=0.775)
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=7.8,
               bbox_to_anchor=(0.5, 0.835), handlelength=2.4, columnspacing=1.0)
    for path in save_figure(fig, "fig7_synthetic_calibration_size", args.output_dir):
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
