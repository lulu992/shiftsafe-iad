#!/usr/bin/env python3
"""Build the manuscript macros and the supplementary table of the synthetic test.

Reads ``results/analysis/revision/rerun/synthetic-calibration-size.json``
(written by ``scripts/analyze_synthetic_calibration_size.py``) and writes

* ``paper/tables/synthetic_macros.tex``: every number that section 5.9 quotes,
  as LaTeX macros, so the text never carries a hand-typed value;
* ``paper/supplement/tables/s_synthetic.tex``: the per-scenario table.

``--check`` regenerates both in memory and fails if the files on disk differ.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
INPUT = REPO / "results" / "analysis" / "revision" / "rerun" / "synthetic-calibration-size.json"
MACROS = REPO / "paper" / "tables" / "synthetic_macros.tex"
TABLE = REPO / "paper" / "supplement" / "tables" / "s_synthetic.tex"
MODE_LABELS = {"oracle": "True", "oracle-clipped": "True, clipped", "estimated": "Protocol"}
GOOD = ("delta=0.25", "delta=0.5", "delta=1")
MODERATE = GOOD + ("delta=1.5",)
SEPARATED = ("delta=2", "delta=3", "delta=4", "delta=6")


def pct(value: float, digits: int = 1) -> str:
    return f"{100.0 * value:.{digits}f}"


def num(value: float) -> str:
    return f"{value:,.0f}"


def build(payload: dict[str, Any]) -> tuple[str, str]:
    cfg = payload["config"]
    head = {(h["scenario"], h["mode"]): h for h in payload["headline"]}
    cells = {(c["scenario"], c["mode"], c["n"]): c for c in payload["cells"]}
    pop = payload["population"]
    nmax = max(cfg["n_grid"])

    def h(scenario: str, mode: str = "estimated") -> dict[str, Any]:
        return head[(scenario, mode)]

    def cell(scenario: str, mode: str, n: int) -> dict[str, Any]:
        return cells[(scenario, mode, n)]

    macros: dict[str, str] = {}
    macros["synReps"] = str(cfg["reps"])
    macros["synDim"] = str(cfg["dim"])
    macros["synTrain"] = str(cfg["n_train"])
    macros["synRef"] = str(cfg["n_reference"])
    macros["synQueries"] = num(cfg["n_query"])
    macros["synNmin"] = str(min(cfg["n_grid"]))
    macros["synNmax"] = num(nmax)
    macros["synEvaluations"] = f"{sum(c['reps'] for c in payload['cells']) * cfg['n_query'] / 1e6:.1f}"
    macros["synMismatches"] = str(sum(c["formula_mismatches"] for c in payload["cells"]))
    for key, scenario in (("Half", "delta=0.5"), ("One", "delta=1"), ("OneHalf", "delta=1.5"),
                          ("Two", "delta=2"), ("Three", "delta=3"), ("Four", "delta=4")):
        macros[f"synAuc{key}"] = f"{pop[scenario]['bayes_domain_auc']:.2f}"
    macros["synAucFour"] = f"{pop['delta=4']['bayes_domain_auc']:.3f}"
    # Accuracy of the 36-image pilot prediction (protocol weights), in points.
    macros["synPilotErrModerate"] = pct(max(h(s)["max_pilot_abs_error"] for s in MODERATE))
    macros["synPilotErrModerateAll"] = pct(max(h(s, m)["max_pilot_abs_error"] for s in MODERATE for m in MODE_LABELS))
    macros["synPilotErrTwo"] = pct(h("delta=2")["max_pilot_abs_error"])
    macros["synPilotErrThree"] = pct(h("delta=3")["max_pilot_abs_error"])
    macros["synPilotErrFour"] = pct(h("delta=4")["max_pilot_abs_error"])
    macros["synPilotErrSix"] = pct(h("delta=6")["max_pilot_abs_error"])
    macros["synPilotErrClipFour"] = pct(h("delta=4", "oracle-clipped")["max_pilot_abs_error"])
    macros["synPilotMedianFour"] = num(h("delta=4")["pilot_median_n_min"])
    macros["synNminMedianFour"] = num(h("delta=4")["median_n_min_nmax"])
    macros["synTruePilotMaxOver"] = pct(max(h(s, "oracle")["max_pilot_signed_error"] for s in payload["population"]))
    macros["synTruePilotMaxUnder"] = pct(-min(h(s, "oracle")["min_pilot_signed_error"] for s in payload["population"]))
    # Clip cap: fully separated scenario becomes finite exactly at 19 x 400.
    macros["synSixFiniteFiveK"] = pct(cell("delta=6", "estimated", 5000)["finite_share"]["mean"])
    macros["synSixFiniteCap"] = pct(cell("delta=6", "estimated", 7600)["finite_share"]["mean"], 0)
    # Strict route.
    macros["synStrictGoodLow"] = pct(min(h(s)["strict_share_nmax"] for s in GOOD))
    macros["synStrictGoodHigh"] = pct(max(h(s)["strict_share_nmax"] for s in GOOD))
    macros["synStrictGoodLowSmall"] = pct(min(h(s)["strict_share_n36"] for s in GOOD))
    macros["synStrictGoodHighSmall"] = pct(max(h(s)["strict_share_n36"] for s in GOOD))
    macros["synStrictOneHalfMax"] = pct(h("delta=1.5")["max_strict_share"])
    macros["synStrictSeparatedMax"] = pct(max(h(s, m)["max_strict_share"] for s in SEPARATED for m in MODE_LABELS))
    macros["synStrictSeparatedNmax"] = pct(max(h(s, m)["strict_share_nmax"] for s in SEPARATED for m in MODE_LABELS))
    macros["synSupportOneHalf"] = pct(h("delta=1.5")["support_share_nmax"], 0)
    macros["synSupportThree"] = pct(h("delta=3")["support_share_nmax"], 0)
    macros["synSupportSix"] = pct(h("delta=6")["support_share_nmax"])
    # ESS.
    macros["synEssSixSmall"] = f"{h('delta=6')['ess_ratio_n36']:.2f}"
    macros["synEssSixLarge"] = f"{h('delta=6')['ess_ratio_nmax']:.3f}"
    macros["synEssPassSixSmall"] = pct(cell("delta=6", "estimated", 36)["ess_pass"]["mean"], 0)
    macros["synEssPopOneHalfTrue"] = f"{pop['delta=1.5']['population_ess_ratio_oracle']:.2f}"
    macros["synEssPopOneHalfClip"] = f"{pop['delta=1.5']['population_ess_ratio_clipped']:.2f}"
    # False alarms among queries with a finite threshold, largest n.
    macros["synFarGoodHigh"] = pct(max(h(s)["far_finite_nmax"] for s in GOOD))
    macros["synFarTwo"] = pct(h("delta=2")["far_finite_nmax"])
    macros["synFarThree"] = pct(h("delta=3")["far_finite_nmax"])
    macros["synFarFour"] = pct(h("delta=4")["far_finite_nmax"])
    macros["synFarSix"] = pct(h("delta=6")["far_finite_nmax"])
    macros["synFarClipFour"] = pct(h("delta=4", "oracle-clipped")["far_finite_nmax"])
    macros["synFarClipSix"] = pct(h("delta=6", "oracle-clipped")["far_finite_nmax"])
    true_far = [h(s, "oracle")["far_finite_nmax"] for s in ("delta=0.25", "delta=0.5", "delta=1", "delta=1.5", "delta=2", "delta=3", "delta=4")]
    macros["synFarTrueLow"] = pct(min(true_far))
    macros["synFarTrueHigh"] = pct(max(true_far))
    macros["synFarTrueMarginalMax"] = pct(max(h(s, "oracle")["far_marginal_nmax"] for s in payload["population"]))
    macros["synTrueFiniteThree"] = pct(h("delta=3", "oracle")["finite_share_nmax"], 0)
    macros["synTrueFiniteFour"] = pct(h("delta=4", "oracle")["finite_share_nmax"], 0)
    macros["synTrueFiniteSix"] = pct(h("delta=6", "oracle")["finite_share_nmax"])
    # Partial support.
    macros["synPartialAuc"] = f"{pop['partial']['bayes_domain_auc']:.2f}"
    macros["synPartialSupport"] = pct(h("partial")["support_share_nmax"])
    macros["synPartialStrictMax"] = pct(h("partial")["max_strict_share"])
    macros["synPartialFarFinite"] = pct(h("partial")["far_finite_nmax"])
    macros["synPartialFarStrict"] = pct(h("partial")["far_strict_nmax"])
    macros["synPartialTrueFinite"] = pct(h("partial", "oracle")["finite_share_nmax"])
    macros["synPartialTrueStrictSmall"] = pct(h("partial", "oracle")["max_strict_share"])
    macros["synPartialTrueStrictLarge"] = pct(h("partial", "oracle")["strict_share_nmax"])

    lines = ["% Generated by scripts/build_synthetic_tables.py from",
             "% results/analysis/revision/rerun/synthetic-calibration-size.json. Do not edit."]
    lines += [f"\\newcommand{{\\{name}}}{{{value}}}" for name, value in macros.items()]
    macro_text = "\n".join(lines) + "\n"

    rows = []
    scenario_names = list(payload["population"])
    for scenario in scenario_names:
        label = "Partial support" if scenario == "partial" else f"$\\delta={scenario.split('=')[1]}$"
        for index, mode in enumerate(MODE_LABELS):
            r = h(scenario, mode)
            far = "---" if r["far_finite_nmax"] is None else pct(r["far_finite_nmax"])
            first = "---" if r["first_n_finite_half"] is None else num(r["first_n_finite_half"])
            pilot_first = "---" if r["pilot_first_n_finite_half"] is None else num(r["pilot_first_n_finite_half"])
            cells_row = [
                label if index == 0 else "",
                f"{pop[scenario]['bayes_domain_auc']:.3f}" if index == 0 else "",
                MODE_LABELS[mode],
                f"{first} / {pilot_first}",
                pct(r["max_pilot_abs_error"]),
                pct(r["finite_share_n36"]),
                pct(r["finite_share_nmax"]),
                f"{r['ess_ratio_n36']:.2f}",
                f"{r['ess_ratio_nmax']:.3f}",
                pct(r["support_share_nmax"]),
                pct(r["strict_share_n36"]),
                pct(r["strict_share_nmax"]),
                far,
            ]
            rows.append(" & ".join(cells_row) + r" \\")
        if scenario != scenario_names[-1]:
            rows.append(r"\addlinespace")
    table = "\n".join([
        r"\begin{table}[t]",
        r"\centering",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{2.6pt}",
        r"\caption{Controlled synthetic test of the calibration-size requirement, means over "
        + macros["synReps"]
        + r" replicates. Source embeddings $N(0,I_8)$, target $N(\delta e_1,I_8)$ or the partial-support mixture; "
        r"AUROC is the Bayes domain-classifier AUROC. Weights: the true density ratio, the true ratio clipped to $[0.05,20]$ "
        r"and normalized, or the protocol's cross-fitted estimate. $n_{50}$: smallest grid size at which half of the "
        r"target queries have a finite weighted threshold, observed / predicted by equation~(7) from the 36-image pilot; "
        r"Err: largest absolute difference between observed and pilot-predicted finite shares over the grid "
        r"(percentage points). Finite, ESS, Support, Strict: share of queries with a finite threshold, calibration ESS "
        r"ratio, share inside the support envelope, and strict-route coverage, at $n=36$ and $n=20{,}000$. FAR: false "
        r"alarms among target-normal queries with a finite threshold at $n=20{,}000$ (nominal 5\%); where few thresholds are "
        r"finite the rate rests on few images.}",
        r"\label{tab:s-synthetic}",
        r"\begin{tabular}{@{}llr l r rr rr r rr r@{}}",
        r"\toprule",
        r" & & & & & \multicolumn{2}{c}{Finite (\%)} & \multicolumn{2}{c}{ESS ratio} & Support & \multicolumn{2}{c}{Strict (\%)} & FAR \\",
        r"\cmidrule(lr){6-7}\cmidrule(lr){8-9}\cmidrule(lr){11-12}",
        r"Scenario & AUROC & Weights & $n_{50}$ & Err & 36 & 20k & 36 & 20k & 20k (\%) & 36 & 20k & (\%) \\",
        r"\midrule",
        *rows,
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
        "",
    ])
    # The weights column reads left; adjust the column spec accordingly.
    table = table.replace(r"\begin{tabular}{@{}llr l r rr rr r rr r@{}}", r"\begin{tabular}{@{}lrl l r rr rr r rr r@{}}")
    return macro_text, table


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    payload = json.loads(INPUT.read_text(encoding="utf-8"))
    macro_text, table = build(payload)
    if args.check:
        ok = MACROS.read_text(encoding="utf-8") == macro_text and TABLE.read_text(encoding="utf-8") == table
        print("synthetic tables up to date" if ok else "synthetic tables differ from the JSON")
        return 0 if ok else 1
    MACROS.write_text(macro_text, encoding="utf-8")
    TABLE.write_text(table, encoding="utf-8")
    print(MACROS)
    print(TABLE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
