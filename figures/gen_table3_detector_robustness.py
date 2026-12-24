#!/usr/bin/env python3
"""Generate the detector robustness LaTeX table from repeated-run analysis."""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean, stdev
from typing import Any


DETECTORS = ("EfficientAD-S", "PatchCore")
CATEGORIES = ("metal_parts", "pcb", "piled_bags")
CATEGORY_LABELS = {
    "metal_parts": "Metal parts",
    "pcb": "PCB",
    "piled_bags": "Piled bags",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--raw-root",
        type=Path,
        required=True,
        help="Directory of <run>/score-consistency.json files with raw-score AUROCs.",
    )
    return parser.parse_args()


def raw_metrics(root: Path) -> dict[str, tuple[float, float, float]]:
    """Raw-score source AUROC, target mean AUROC, and RobustAD ARD per run id."""
    values = {}
    for path in sorted(root.glob("*/score-consistency.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        shifts = {int(row["shift"]): float(row["captured_auroc"]) for row in payload["shifts"]}
        source = shifts.pop(0)
        targets = list(shifts.values())
        values[str(payload["run_id"])] = (
            source,
            mean(targets),
            mean(min(0.0, target - source) for target in targets),
        )
    return values


def load_runs(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("artifact_type") != "repeated_experiment_analysis":
        raise ValueError(f"Unexpected analysis artifact: {path}")
    runs = payload.get("detector_runs", [])
    if not runs:
        raise ValueError(f"No detector runs found: {path}")
    return runs


def metric(values: list[float]) -> str:
    scaled = [100.0 * float(value) for value in values]
    average = mean(scaled)
    if len(scaled) == 1:
        return f"${average:.1f}$"
    return f"${average:.1f} \\pm {stdev(scaled):.1f}$"


def table_rows(runs: list[dict[str, Any]], raw: dict[str, tuple[float, float, float]]) -> list[str]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for run in runs:
        grouped[(str(run["detector"]), str(run["category"]))].append(run)

    rows = []
    for detector_index, detector in enumerate(DETECTORS):
        if detector_index:
            rows.append(r"\midrule")
        for category in CATEGORIES:
            group = sorted(grouped[(detector, category)], key=lambda item: int(item["seed"]))
            if not group:
                raise ValueError(f"Missing detector group: {detector}/{category}")
            rows.append(
                " & ".join(
                    (
                        detector,
                        CATEGORY_LABELS[category],
                        metric([float(item["source_image_auroc"]) for item in group]),
                        metric([float(item["target_mean_image_auroc"]) for item in group]),
                        metric([float(item["robustad_ard"]) for item in group]),
                        metric([raw[str(item["run_id"])][0] for item in group]),
                        metric([raw[str(item["run_id"])][1] for item in group]),
                        metric([raw[str(item["run_id"])][2] for item in group]),
                    )
                )
                + r" \\"
            )
    return rows


def main() -> int:
    args = parse_args()
    runs = load_runs(args.input)
    raw = raw_metrics(args.raw_root)
    missing = [str(run["run_id"]) for run in runs if str(run["run_id"]) not in raw]
    if missing:
        raise ValueError(f"No raw-score audit for runs: {missing}")
    lines = [
        r"\begin{table}[t]",
        r"\centering",
        r"\footnotesize",
        r"\setlength{\tabcolsep}{2.5pt}",
        r"\caption{Detector robustness under RobustAD visual shifts. Values are mean $\pm$ sample standard deviation across the five fixed seeds and are reported in percent. Target is the mean image AUROC across named target shifts. ARD is the RobustAD Average Relative Drop (equation~\eqref{eq:ard}), the mean AUROC loss per target shift in percentage points, not divided by the source AUROC; values closer to zero indicate less degradation. Benchmark-reported values use Anomalib's normalized and clipped scores; raw-score values use the scores that calibration receives. The two differ only for EfficientAD-S, where post-processing changes the source AUROC as well (for example 82.5 against 84.6 on metal parts) and the largest target change comes from clipping ties under the first metal-part background change (section~\ref{sec:score-audit}).}",
        r"\label{tab:detector-robustness}",
        r"\begin{tabular}{@{}lllll lll@{}}",
        r"\toprule",
        r" & & \multicolumn{3}{c}{Benchmark-reported} & \multicolumn{3}{c}{Raw score} \\",
        r"\cmidrule(lr){3-5}\cmidrule(l){6-8}",
        r"Detector & Category & Source & Target & ARD & Source & Target & ARD \\",
        r"\midrule",
        *table_rows(runs, raw),
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
        "",
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines), encoding="utf-8")
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
