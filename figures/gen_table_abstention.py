#!/usr/bin/env python3
"""Generate the abstention-decomposition table.

Reads the output of scripts/analyze_abstention_decomposition.py for RobustAD
and AeBAD-S and writes paper/tables/table_abstention.tex.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

CATEGORY = {"metal_parts": "Metal parts", "pcb": "PCB", "piled_bags": "Piled bags", "aebad_s": "AeBAD-S"}


def parse_args() -> argparse.Namespace:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--robustad", type=Path,
                        default=root / "results/analysis/revision/r2/abstention-decomposition-robustad.json")
    parser.add_argument("--aebad", type=Path,
                        default=root / "results/analysis/revision/r2/abstention-decomposition-aebad.json")
    parser.add_argument("--output", type=Path, default=root / "paper/tables/table_abstention.tex")
    return parser.parse_args()


def pct(value: float | None) -> str:
    if value is None:
        return "---"
    v = 100 * value
    if 0 < v < 0.05:
        return "$<$0.1"
    return f"{v:.1f}"


def row(label_a: str, label_b: str, item: dict) -> str:
    r = item["rates"]
    s = item["share_of_resolution_failures"]
    cells = [
        pct(r["resolution"]), pct(s["resolution_fixed_by_n1000"]), pct(s["resolution_capped"]),
        pct(r["ess"]), pct(r["ess_blind_images"]), pct(r["support"]),
        pct(r["coverage_without_resolution"]), pct(r["coverage_without_ess"]),
        pct(r["coverage_without_support"]), pct(r["coverage_at_n1000"]), pct(r["automatic"]),
    ]
    return f"{label_a} & {label_b} & " + " & ".join(cells) + r" \\"


def main() -> int:
    args = parse_args()
    robustad = json.loads(args.robustad.read_text())
    aebad = json.loads(args.aebad.read_text())
    lines = [
        r"\begin{table}[t]",
        r"\centering",
        r"\footnotesize",
        r"\setlength{\tabcolsep}{1.9pt}",
        r"\caption{Sources of the review burden of the strict deterministic route, in percent of target "
        r"images pooled over seeds and named shifts. Resolution: the weighted threshold is infinite; the "
        r"next two columns give the share of these images that a calibration set of 1{,}000 images with "
        r"the same weight profile would resolve, and the share whose requirement is set by the clipping "
        r"range (query weight at the upper clip, every calibration weight at the lower clip, "
        r"$n_{\min}=7{,}600$). ESS: the global ESS ratio is below 0.30; ESS blind: every calibration "
        r"weight is clipped to one value, so the ratio is 1 by construction and the gate cannot fail. "
        r"Support: outside the source $k$-nearest-neighbor envelope. The checks overlap. The "
        r"counterfactual columns give the automatic coverage when one check is removed and the others "
        r"are kept, and when the calibration set grows to 1{,}000 images with the ESS ratio held fixed; "
        r"Strict is the observed coverage.}",
        r"\label{tab:abstention}",
        r"\begin{tabular}{@{}ll rrr rr r rrrr r@{}}",
        r"\toprule",
        r" & & \multicolumn{3}{c}{Finite resolution} & \multicolumn{2}{c}{ESS} & & "
        r"\multicolumn{4}{c}{Coverage without} & \\",
        r"\cmidrule(lr){3-5}\cmidrule(lr){6-7}\cmidrule(lr){9-12}",
        r"Category & Detector & Fail & $n\leq$1k & Clip & Fail & Blind & Support & Resol. & ESS & "
        r"Support & $n$=1k & Strict \\",
        r"\midrule",
    ]
    prev = None
    order = {"metal_parts": 0, "pcb": 1, "piled_bags": 2}
    for item in sorted(robustad["groups"], key=lambda g: (order[g["category"]], g["detector"])):
        cat = CATEGORY[item["category"]]
        if prev is not None and cat != prev:
            lines.append(r"\addlinespace")
        lines.append(row(cat if cat != prev else "", item["detector"], item))
        prev = cat
    lines.append(r"\addlinespace")
    lines.append(row("RobustAD", "both", robustad["overall"]))
    lines.append(r"\midrule")
    for i, item in enumerate(aebad["groups"]):
        lines.append(row("AeBAD-S" if i == 0 else "", item["detector"], item))
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    args.output.write_text("\n".join(lines), encoding="utf-8")
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
