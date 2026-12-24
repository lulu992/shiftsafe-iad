#!/usr/bin/env python3
"""Generate the target-reference pool size and composition table.

For every RobustAD category and named target condition the table lists the
target images (normal and anomalous), the size and anomalous share of the
mixed and score-trimmed reference pools, and the oracle-normal pool size.
Score-trimmed composition depends on the detector and is averaged over seeds.
Input is ``scripts/analyze_density_ratio_diagnostics.py`` output.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from paper_plot_style import CATEGORY_LABELS, SHIFT_NAMES


CATEGORIES = ("metal_parts", "pcb", "piled_bags")
DETECTORS = ("EfficientAD-S", "PatchCore")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def single(values: Any) -> int:
    distinct = set(values)
    if len(distinct) != 1:
        raise ValueError(f"Expected one value across seeds, got {sorted(distinct)}")
    return int(next(iter(distinct)))


def main() -> int:
    args = parse_args()
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    groups = {
        (g["regime"], g["detector"], g["category"], int(g["shift"])): g
        for g in payload["groups"]
    }
    seeds = sorted({len(g["seeds"]) for g in payload["groups"]})
    lines = [
        r"\begin{table}[t]",
        r"\centering",
        r"\footnotesize",
        r"\setlength{\tabcolsep}{4pt}",
        r"\caption{Target-reference pools for every named RobustAD condition. The mixed "
        r"pool is the whole unlabeled target batch; the score-trimmed pool keeps the "
        r"lowest-scoring half, so its anomalous share depends on the detector (mean over "
        + " or ".join(str(s) for s in seeds)
        + r" seeds); the diagnostic oracle-normal pool consists of the target-normal "
        r"images counted in the third column. Every run calibrates on 36 source-normal images. The prospective "
        r"split uses a random half of each batch as the reference pool.}",
        r"\label{tab:reference-pools}",
        r"\begin{tabular}{@{}ll rr rrr@{}}",
        r"\toprule",
        r" & & \multicolumn{2}{c}{Mixed pool} & \multicolumn{3}{c}{Score-trimmed pool} \\",
        r"\cmidrule(lr){3-4}\cmidrule(l){5-7}",
        r"Category & Condition & Images & Anom.\ (\%) & Images & \multicolumn{2}{c}{Anom.\ (\%)} \\",
        r" & & (normal/anom.) & & & EfficientAD-S & PatchCore \\",
        r"\midrule",
    ]
    for index, category in enumerate(CATEGORIES):
        if index:
            lines.append(r"\addlinespace")
        shifts = sorted(
            {shift for (regime, _, cat, shift) in groups if cat == category and shift != 0}
        )
        for position, shift in enumerate(shifts):
            mixed = groups[("mixed", DETECTORS[0], category, shift)]
            normal = single(mixed["target_normal_images"])
            anomalous = single(mixed["target_anomalous_images"])
            mixed_size = mixed["target_reference_count"]["mean"]
            mixed_share = 100 * mixed["target_reference_anomaly_fraction"]["mean"]
            trimmed = [groups[("score_trimmed", d, category, shift)] for d in DETECTORS]
            trimmed_size = {int(t["target_reference_count"]["mean"]) for t in trimmed}
            if len(trimmed_size) != 1:
                raise ValueError(f"Score-trimmed size differs by detector for {category} {shift}")
            oracle = groups[("oracle_normal", DETECTORS[0], category, shift)]
            if int(oracle["target_reference_count"]["mean"]) != normal:
                raise ValueError(f"Oracle pool differs from the normal images for {category} {shift}")
            label = CATEGORY_LABELS[category] if position == 0 else ""
            lines.append(
                f"{label} & {SHIFT_NAMES[category][shift]} & "
                f"{normal + anomalous} ({normal}/{anomalous}) & {mixed_share:.1f} & "
                f"{trimmed_size.pop()} & "
                + " & ".join(
                    f"{100 * t['target_reference_anomaly_fraction']['mean']:.1f}" for t in trimmed
                )
                + " \\\\"
            )
            if int(mixed_size) != normal + anomalous:
                raise ValueError(f"Mixed pool is not the whole batch for {category} {shift}")
    lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}", ""])
    args.output.write_text("\n".join(lines), encoding="utf-8")
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
