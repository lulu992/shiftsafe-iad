#!/usr/bin/env python3
"""Generate the calibration and review operating-point LaTeX table."""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean
from typing import Any


DETECTORS = ("EfficientAD-S", "PatchCore")
CATEGORIES = ("metal_parts", "pcb", "piled_bags")
CATEGORY_LABELS = {
    "metal_parts": "Metal parts",
    "pcb": "PCB",
    "piled_bags": "Piled bags",
}
METHODS = (
    ("ordinary_conformal_matched_resolution", "Ordinary, resolution mask"),
    ("weighted_conformal_matched_resolution", "Weighted, resolution mask"),
    ("weighted_conformal_ess_support_gate", "Weighted, resolution + gates"),
    ("weighted_conformal_randomized_monte_carlo", "Weighted, randomized"),
    ("weighted_randomized_matched_ess_support", "Weighted, randomized + gates"),
)
METRICS = (
    "automatic_coverage",
    "false_alarm_rate_total_normal",
    "miss_rate_total_anomalous",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--conditional", type=Path, required=True,
                        help="feasibility-predictiveness JSON with pooled conditional errors")
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def load_rows(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("artifact_type") != "risk_coverage_rows":
        raise ValueError(f"Unexpected risk-coverage artifact: {path}")
    rows = payload.get("rows", [])
    if not rows:
        raise ValueError(f"No risk-coverage rows found: {path}")
    return rows


SEED_WORDS = {3: "three", 4: "four", 5: "five", 6: "six"}


def format_rate(value: float) -> str:
    percentage = 100.0 * value
    if percentage == 0.0:
        return "0.0"
    if percentage < 0.05:
        return r"$<$0.1"
    return f"{percentage:.1f}"


def format_cells(values: list[float]) -> list[str]:
    """Coverage, false alarms, and escape; errors are undefined at full review."""
    coverage, *errors = values
    if coverage == 0.0:
        return [format_rate(coverage), *(r"\textemdash" for _ in errors)]
    return [format_rate(value) for value in values]


def aggregate(rows: list[dict[str, Any]]) -> dict[tuple[str, str, str], list[str]]:
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if row.get("analysis_tag") is not None:
            continue
        key = (str(row["detector"]), str(row["category"]), str(row["method"]))
        grouped[key].append(row)

    output = {}
    for detector in DETECTORS:
        for category in CATEGORIES:
            for method, _ in METHODS:
                group = grouped.get((detector, category, method), [])
                if not group:
                    raise ValueError(f"Missing rows for {detector}/{category}/{method}")
                values = [
                    mean(float(row[metric]) for row in group) for metric in METRICS
                ]
                output[(detector, category, method)] = format_cells(values)
    return output


def conditional_cells(path: Path) -> dict[tuple[str, str, str], list[str]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    cells = {}
    for row in payload["conditional_errors"]:
        cells[(row["detector"], row["category"], row["method"])] = [
            r"\textemdash" if row[key] is None else format_rate(float(row[key]))
            for key in ("far_auto", "escape_auto")
        ]
    return cells


def main() -> int:
    args = parse_args()
    rows = load_rows(args.input)
    seed_count = len({int(row["seed"]) for row in rows})
    values = aggregate(rows)
    conditional = conditional_cells(args.conditional)
    for key, cells in values.items():
        values[key] = [*cells, *conditional[key]]
    body = []
    for category_index, category in enumerate(CATEGORIES):
        if category_index:
            body.append(r"\addlinespace")
        for method_index, (method, label) in enumerate(METHODS):
            body.append(
                " & ".join(
                    (
                        CATEGORY_LABELS[category] if method_index == 0 else "",
                        label,
                        *(
                            cell
                            for detector in DETECTORS
                            for cell in values[(detector, category, method)]
                        ),
                    )
                )
                + r" \\"
            )

    lines = [
        r"\begin{table}[t]",
        r"\centering",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{2.8pt}",
        r"\caption{Operating points of five decision rules on the named RobustAD target shifts. "
        r"Auto is the percentage of target images decided automatically, and the review rate is "
        r"100 minus Auto; FAR is the percentage of "
        r"all target-normal images falsely flagged; Esc. (escape) is the percentage of all target-anomalous "
        r"images released as normal. Values are macro-averaged over shifts and then over "
        + SEED_WORDS.get(seed_count, str(seed_count)) + r" seeds, so they differ slightly from the "
        r"pooled counts of Figure~\ref{fig:review-failure-map} and section~\ref{sec:boundary} "
        r"(for example 0.2\% here against 12 of 5,000 EfficientAD-S metal-part images, 0.24\%, pooled). "
        r"Resolution-mask rows review only queries whose ordinary or weighted threshold is "
        r"infinite; ``+ gates'' rows also review every query that fails the global ESS or the "
        r"local support gate, and the deterministic one is the strict route of section~\ref{sec:boundary}. "
        r"Randomized rules average 256 Monte Carlo draws. FAR$|$A and Esc.$|$A are the conditional "
        r"rates among the automatically decided normal and anomalous images, pooled over seeds and "
        r"shifts. A dash marks full review: no image is decided automatically, so no automatic "
        r"error can occur, or an automatic subset without images of that class.}",
        r"\label{tab:calibration-review}",
        r"\begin{tabular}{@{}ll rrrrr rrrrr@{}}",
        r"\toprule",
        r" & & \multicolumn{5}{c}{EfficientAD-S} & \multicolumn{5}{c}{PatchCore} \\",
        r"\cmidrule(lr){3-7}\cmidrule(l){8-12}",
        r"Category & Decision rule & Auto & FAR & Esc. & FAR & Esc. & Auto & FAR & Esc. & FAR & Esc. \\",
        r" & & & & & $|$A & $|$A & & & & $|$A & $|$A \\",
        r"\midrule",
        *body,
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
