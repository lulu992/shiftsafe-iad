#!/usr/bin/env python3
"""Generate the source-condition negative-control table (results section)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

CATEGORY = {"metal_parts": "Metal parts", "pcb": "PCB", "piled_bags": "Piled bags", "aebad_s": "AeBAD-S"}
ORDER = ("metal_parts", "pcb", "piled_bags", "aebad_s")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def pct(value: float) -> str:
    return f"{100 * value:.1f}"


def main() -> int:
    args = parse_args()
    items = []
    for path in args.input:
        items.extend(json.loads(path.read_text(encoding="utf-8"))["summary"])
    items.sort(key=lambda item: (ORDER.index(item["category"]), item["detector"]))
    rows = []
    previous = None
    for item in items:
        null = item["exchangeable_null"]
        mixed = item["source_test_mixed"]
        oracle = item["source_test_oracle_normal"]
        if previous is not None and previous != item["category"]:
            rows.append(r"\addlinespace")
        label = CATEGORY[item["category"]] if previous != item["category"] else ""
        previous = item["category"]
        rows.append(
            " & ".join(
                (
                    label,
                    item["detector"],
                    f"{null['domain_auc']:.2f}",
                    f"{null['n_min_median']:.0f}",
                    pct(null["ess_failure"]),
                    pct(null["strict_coverage"]),
                    f"{oracle['domain_auc']:.2f}",
                    f"{mixed['n_min_median']:,.0f}",
                    pct(mixed["ordinary_ungated_far"]),
                    pct(mixed["strict_coverage"]),
                )
            )
            + r" \\"
        )
    lines = [
        r"\begin{table}[t]",
        r"\centering",
        r"\footnotesize",
        r"\setlength{\tabcolsep}{3pt}",
        r"\caption{Source-condition negative control, means over seeds (median for $n_{\min}$). "
        r"Exchangeable null: a random half of the source-normal training images, outside the "
        r"calibration split, serves as the target batch, and the pipeline is applied unchanged. "
        r"Source test: the benchmark's own source test split (RobustAD domain 0, AeBAD-S same); "
        r"its domain AUROC uses only the normal test images as the reference pool, so it measures "
        r"acquisition differences rather than anomalies. AUROC is the cross-fitted "
        r"domain-classifier AUROC; $n_{\min}$ is the calibration size the median query needs "
        r"(available: 36 for RobustAD, 104 for AeBAD-S); ESS fail is the share of seeds whose ESS "
        r"ratio is below 0.30; FAR is the share of source-test normal images flagged by the "
        r"ordinary threshold without any gate (nominal 5\%); Strict is the automatic coverage of "
        r"the strict deterministic route.}",
        r"\label{tab:negative-control}",
        r"\begin{tabular}{@{}ll rrrr rrrr@{}}",
        r"\toprule",
        r" & & \multicolumn{4}{c}{Exchangeable null} & \multicolumn{4}{c}{Source test condition} \\",
        r"\cmidrule(lr){3-6}\cmidrule(l){7-10}",
        r"Benchmark & Detector & AUROC & $n_{\min}$ & ESS fail & Strict & AUROC & $n_{\min}$ & FAR & Strict \\",
        r" & & & & (\%) & (\%) & & & (\%) & (\%) \\",
        r"\midrule",
        *rows,
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
        "",
    ]
    args.output.write_text("\n".join(lines), encoding="utf-8")
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
