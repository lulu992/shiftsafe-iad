#!/usr/bin/env python3
"""Write the LaTeX tables of the supplementary material from analysis outputs.

Every table is generated from the stored revision analyses under
``results/analysis/revision/rerun`` (five-seed RobustAD matrix and AeBAD-S),
so no number is copied by hand. Output: ``paper/supplement/tables/*.tex``.
"""

from __future__ import annotations

import json
from pathlib import Path
from statistics import mean, stdev
from typing import Any

REPO = Path(__file__).resolve().parents[1]
RERUN = REPO / "results" / "analysis" / "revision" / "rerun"
OUT = REPO / "paper" / "supplement" / "tables"
CATEGORY = {"metal_parts": "Metal parts", "pcb": "PCB", "piled_bags": "Piled bags", "aebad_s": "AeBAD-S"}
SHIFT = {
    "metal_parts": {1: "Ambient light", 2: "Position", 3: "Rotation", 4: "Scale", 5: "Background 1", 6: "Background 2"},
    "pcb": {1: "Lighting", 2: "White balance", 3: "Rotation", 4: "Position", 5: "Shadow"},
    "piled_bags": {1: "Lighting", 2: "Background", 3: "Position, rotation", 4: "Scale", 5: "Shadow"},
    "aebad_s": {1: "Background", 2: "Illumination", 3: "View"},
}
DETECTORS = ("EfficientAD-S", "PatchCore")


def load(name: str) -> dict[str, Any]:
    return json.loads((RERUN / name).read_text(encoding="utf-8"))


def detector_of(run_id: str) -> str:
    return "PatchCore" if run_id.startswith("patchcore") else "EfficientAD-S"


def category_of(run_id: str) -> str:
    return next(c for c in CATEGORY if c in run_id)


def table(label: str, caption: str, spec: str, header: list[str], rows: list[str], size: str = "\\small") -> str:
    lines = [
        "\\begin{table}[htbp]",
        "\\centering",
        size,
        f"\\caption{{{caption}}}",
        f"\\label{{{label}}}",
        f"\\begin{{tabular}}{{{spec}}}",
        "\\toprule",
        *header,
        "\\midrule",
        *rows,
        "\\bottomrule",
        "\\end{tabular}",
        "\\end{table}",
        "",
    ]
    return "\n".join(lines)


def run_records() -> str:
    repeated = load("rerun-30/repeated.json")
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for run in repeated["detector_runs"]:
        groups.setdefault((run["detector"], run["category"]), []).append(run)
    rows = []
    for detector in DETECTORS:
        for category in ("metal_parts", "pcb", "piled_bags"):
            runs = groups[(detector, category)]
            minutes = [float(r["training_seconds"]) / 60 for r in runs]
            memory = [float(r["peak_memory_mib"]) for r in runs]
            seeds = ", ".join(str(r["seed"]) for r in sorted(runs, key=lambda r: r["seed"]))
            rows.append(
                f"{detector} & {CATEGORY[category]} & {seeds} & "
                f"${mean(minutes):.1f} \\pm {stdev(minutes):.1f}$ & "
                f"${mean(memory):.0f} \\pm {stdev(memory):.0f}$ \\\\"
            )
    return table(
        "tab:s-run-records",
        "Run records of the 30 RobustAD detector runs. Training time and peak GPU "
        "memory are mean $\\pm$ sample standard deviation over seeds. EfficientAD-S "
        "ran 70,000 steps on NVIDIA A100 GPUs, PatchCore built its memory bank on "
        "NVIDIA L40S GPUs; PyTorch 2.5.1, CUDA 12.4, Anomalib 2.4.2, 32-bit floating "
        "point, batch size 1. Several EfficientAD-S runs shared one GPU, four at a time, "
        "so their wall-clock training times vary with the load.",
        "@{}llcrr@{}",
        ["Detector & Category & Seeds & Training time (min) & Peak memory (MiB) \\\\"],
        rows,
    )


def reproduction() -> str:
    payload = load("reproduction-check-all.json")
    rows = []
    for detector in DETECTORS:
        for scope, keep in (("source", lambda s: s == 0), ("target shifts", lambda s: s != 0)):
            sub = [r for r in payload["rows"] if detector_of(r["run_id"]) == detector and keep(int(r["shift"]))]
            cells = []
            for key in ("reported_auroc", "raw_auroc", "domain_auc", "ess_ratio", "gate_coverage"):
                diffs = [float(r[f"{key}_abs_diff"]) for r in sub]
                scale = 100.0 if "auroc" in key or key == "gate_coverage" else 1.0
                digits = 2 if scale == 100.0 else 4
                cells.append(f"{scale * mean(diffs):.{digits}f} / {scale * max(diffs):.{digits}f}")
            rows.append(f"{detector} & {scope} & {len(sub)} & " + " & ".join(cells) + " \\\\")
    return table(
        "tab:s-reproduction",
        "Comparison of the reported matrix with the earlier three-seed execution "
        "(seeds 42, 123, and 2026 on an NVIDIA GeForce RTX 4090 D) for the 18 runs "
        "that both contain. Each cell is the mean / maximum absolute difference; "
        "AUROCs and gate coverage in percentage points, domain-classifier AUROC and "
        "ESS ratio as fractions. The compound-gate coverage is identical in every "
        "run--shift pair.",
        "@{}llr ccccc@{}",
        [
            "Detector & Shifts & Pairs & Reported & Raw & Domain & ESS & Gate \\\\",
            " & & & AUROC & AUROC & AUROC & ratio & coverage \\\\",
        ],
        rows,
        "\\footnotesize",
    )


def density_ratio() -> str:
    payload = load("density-ratio-diagnostics-robustad.json")
    rows = []
    for detector in DETECTORS:
        for category in ("metal_parts", "pcb", "piled_bags"):
            groups = sorted(
                (g for g in payload["groups"] if g["regime"] == "mixed" and g["detector"] == detector
                 and g["category"] == category and int(g["shift"]) != 0),
                key=lambda g: int(g["shift"]),
            )
            for index, g in enumerate(groups):
                auc, ess, unsup = g["domain_auc"], g["calibration_ess_ratio"], g["unsupported_rate"]
                label = f"{detector} & {CATEGORY[category]}" if index == 0 else " & "
                rows.append(
                    f"{label} & {SHIFT[category][int(g['shift'])]} & "
                    f"${auc['mean']:.3f} \\pm {auc['sample_std'] or 0:.3f}$ & "
                    f"${ess['mean']:.3f} \\pm {ess['sample_std'] or 0:.3f}$ & "
                    f"{g['degenerate_equal_weight_seeds']}/{len(g['seeds'])} & "
                    f"{100 * unsup['mean']:.1f} \\\\"
                )
            rows.append("\\addlinespace")
    rows.pop()
    return table(
        "tab:s-density-ratio",
        "Density-ratio diagnostics of the mixed reference pool for every detector, "
        "category, and named condition (mean $\\pm$ sample standard deviation over "
        "five seeds). Equal-weight seeds counts seeds in which clipping sets every "
        "source weight to the same value, so that the ESS ratio is 1 by construction. "
        "Unsup.\\ is the share of target images outside the source support "
        "envelope.",
        "@{}lll ccrr@{}",
        ["Detector & Category & Condition & Domain AUROC & ESS ratio & Equal-weight & Unsup.\\ (\\%) \\\\",
         " & & & & & seeds & \\\\"],
        rows,
        "\\footnotesize",
    )


def calibration_size() -> str:
    payload = load("calibration-size-rerun-30.json")
    rows = []
    for detector in DETECTORS:
        for category in ("metal_parts", "pcb", "piled_bags"):
            items = sorted(
                (s for s in payload["summary"] if s["detector"] == detector and s["category"] == category
                 and int(s["shift"]) != 0),
                key=lambda s: int(s["shift"]),
            )
            for index, s in enumerate(items):
                share = s["finite_share_at"]
                label = f"{detector} & {CATEGORY[category]}" if index == 0 else " & "
                rows.append(
                    f"{label} & {SHIFT[category][int(s['shift'])]} & {s['n_min_median']:,.0f} & "
                    + " & ".join(f"{100 * share[n]:.0f}" for n in ("36", "100", "1000", "5000"))
                    + " \\\\"
                )
            rows.append("\\addlinespace")
    rows.pop()
    return table(
        "tab:s-calibration-size",
        "Calibration-set size required for a finite query-weighted threshold "
        "(equation~(7) of the main text) at $\\alpha=0.05$. $n_{\\min}$ is the median "
        "over target queries, pooled over five seeds; the remaining columns give the "
        "percentage of target queries whose threshold would be finite with $n$ "
        "calibration images of the same weight profile. Every run has $n=36$. The "
        "rule reproduces all 190 stored finite or infinite threshold patterns.",
        "@{}lll r rrrr@{}",
        ["Detector & Category & Condition & Median & \\multicolumn{4}{c}{Finite at $n=$ (\\%)} \\\\",
         " & & & $n_{\\min}$ & 36 & 100 & 1000 & 5000 \\\\"],
        rows,
        "\\footnotesize",
    )


def gate_sensitivity(name: str, label: str, benchmark: str) -> str:
    payload = load(name)
    rows = []
    for scope in DETECTORS:
        for factor_index, factor in enumerate(dict.fromkeys(r["factor"] for r in payload["one_factor"])):
            items = [r for r in payload["one_factor"] if r["scope"] == scope and r["factor"] == factor]
            for tag in dict.fromkeys(r["tag"] for r in items):
                det = next(r for r in items if r["tag"] == tag and r["route"] == "deterministic")
                ran = next(r for r in items if r["tag"] == tag and r["route"] == "randomized")
                setting = det["configuration"].replace("_", " ")
                rows.append(
                    f"{scope if factor_index == 0 and tag == items[0]['tag'] else ''} & {setting} & "
                    f"{100 * det['automatic_coverage']:.2f} & {100 * ran['automatic_coverage']:.2f} & "
                    f"{100 * ran['false_alarm_rate_total_normal']:.2f} & "
                    f"{100 * ran['miss_rate_total_anomalous']:.2f} \\\\"
                )
        rows.append("\\addlinespace")
    rows.pop()
    return table(
        label,
        f"One-factor gate sensitivity on {benchmark} by detector, pooled over target "
        "shifts. Each row changes one setting from the primary configuration "
        "($\\alpha=0.05$, ESS 0.30, support quantile 0.95, $k=5$, 32 PCA components, "
        "weight clip $[0.05,20]$). Deterministic and randomized columns give the "
        "automatic coverage of the two gated routes; FAR and escape refer to the "
        "randomized route. All values in percent.",
        "@{}ll rrrr@{}",
        ["Detector & Setting & Det.\\ coverage & Rand.\\ coverage & FAR & Escape \\\\"],
        rows,
        "\\footnotesize",
    )


def cond(value: float | None) -> str:
    return "\\textemdash" if value is None else f"{100 * value:.1f}"


def density_free() -> str:
    names = {"no_gate": "Ordinary, no gate", "knn": "Ordinary + $k$NN gate",
             "mahalanobis": "Ordinary + Mahalanobis gate", "shiftsafe": "Weighted + ESS + support"}
    rows = []
    for name, benchmark in (("density-free-gates-robustad.json", "RobustAD"), ("density-free-gates-aebad.json", "AeBAD-S")):
        payload = load(name)
        for scope in DETECTORS:
            for route in ("deterministic", "randomized"):
                for index, gate in enumerate(names):
                    r = next(x for x in payload["rows"] if x["scope"] == scope and x["route"] == route and x["gate"] == gate)
                    lead = f"{benchmark} & {scope} & {route}" if index == 0 else " & & "
                    rows.append(
                        f"{lead} & {names[gate]} & {100 * r['automatic_coverage']:.1f} & "
                        f"{100 * r['false_alarm_rate_total_normal']:.1f} & {100 * r['miss_rate_total_anomalous']:.1f} & "
                        f"{cond(r['false_alarm_rate_auto_normal'])} & {cond(r['miss_rate_auto_anomalous'])} \\\\"
                    )
            rows.append("\\addlinespace")
    rows.pop()
    return table(
        "tab:s-density-free",
        "Density-ratio-free review gates against the weighted route, by benchmark, "
        "detector, and route, pooled over target shifts. Coverage is the percentage "
        "of target images decided automatically; FAR and escape are over all normal "
        "and all anomalous target images; the last two columns are the same errors "
        "among the automatically decided normal and anomalous images.",
        "@{}llll rrr rr@{}",
        ["Benchmark & Detector & Route & Gate & Coverage & FAR & Escape & FAR & Escape \\\\",
         " & & & & & & & (auto) & (auto) \\\\"],
        rows,
        "\\scriptsize",
    )


def score_clipping() -> str:
    payload = load("score-clipping.json")
    rows = []
    for r in payload["rows"]:
        if int(r["shift"]) == 0:
            continue
        if abs(r["reported_auroc"] - 0.5) < 1e-6 or abs(r["reported_minus_raw"]) > 0.10:
            seed = r["run_id"].split("-seed")[1].split("-")[0]
            category = category_of(r["run_id"])
            rows.append(
                f"{detector_of(r['run_id'])} & {CATEGORY[category]} & {SHIFT[category][int(r['shift'])]} & {seed} & "
                f"{100 * r['raw_auroc']:.1f} & {100 * r['reported_auroc']:.2f} & "
                f"{100 * r['share_above_source_max']:.0f} & {100 * r['share_beyond_clip_to_1_bound']:.0f} \\\\"
            )
    return table(
        "tab:s-clipping",
        "Run--shift pairs whose reported AUROC is exactly 50\\% or differs from the "
        "raw-score AUROC by more than 10 points. Above max is the percentage of raw "
        "target scores above the largest exported source score; beyond bound is the "
        "percentage above $1.5\\,s_{\\max}-0.5\\,s_{\\min}$, where Anomalib's range "
        "normalization saturates at 1 for any threshold in the source range. The "
        "exported source range approximates Anomalib's validation statistics, which "
        "the checkpoints do not store.",
        "@{}lllr rrrr@{}",
        ["Detector & Category & Condition & Seed & Raw & Reported & Above & Beyond \\\\",
         " & & & & AUROC & AUROC & max (\\%) & bound (\\%) \\\\"],
        rows,
        "\\footnotesize",
    )


def negative_control() -> str:
    rows = []
    blocks = (
        ("exchangeable_null", "Exchangeable null"),
        ("source_test_mixed", "Source test, mixed"),
        ("source_test_oracle_normal", "Source test, normal only"),
        ("source_test_prospective", "Source test, prospective"),
    )
    items = []
    for name in ("source-negative-control-robustad.json", "source-negative-control-aebad.json"):
        items.extend(load(name)["summary"])
    order = list(CATEGORY)
    items.sort(key=lambda item: (order.index(item["category"]), item["detector"]))
    for index, item in enumerate(items):
        if index:
            rows.append("\\addlinespace")
        for position, (block, label) in enumerate(blocks):
            b = item[block]
            supported = b.get("supported_share")
            if supported is None:
                supported = 1 - b["unsupported_rate"]
            n_min = b.get("n_min_median")
            rand = b.get("randomized_gated_coverage")
            far = b.get("ordinary_ungated_far")
            rows.append(
                " & ".join(
                    (
                        CATEGORY[item["category"]] if position == 0 else "",
                        item["detector"] if position == 0 else "",
                        label,
                        f"{b['domain_auc']:.3f}",
                        f"{b['ess_ratio']:.2f}",
                        f"{100 * b['ess_failure']:.0f}",
                        "--" if n_min is None else f"{n_min:,.0f}",
                        f"{100 * b['weighted_finite_share']:.1f}",
                        f"{100 * supported:.1f}",
                        f"{100 * b['strict_coverage']:.1f}",
                        "--" if rand is None else f"{100 * rand:.1f}",
                        "--" if far is None else f"{100 * far:.1f}",
                    )
                )
                + " \\\\"
            )
    return table(
        "tab:s-negative-control",
        "Source-condition negative control in detail; means over seeds, median for $n_{\\min}$ "
        "(computed for the null and the mixed pool). Finite: share of queries with a finite "
        "weighted threshold at the run's calibration size; Supported: share inside the support "
        "envelope; Strict and Rand.: automatic coverage of the strict deterministic route and of "
        "the randomized gated route; FAR: share of source-test normal images flagged by the "
        "ordinary threshold without gates. ESS fail is the share of seeds below the 0.30 cut-off. "
        "The prospective rows audit only the query half of each split.",
        "@{}lll rrrr rrrr r@{}",
        ["Benchmark & Detector & Control & Domain & ESS & ESS & $n_{\\min}$ & Finite & Supp. & Strict & Rand. & FAR \\\\",
         " & & & AUROC & ratio & fail (\\%) & & (\\%) & (\\%) & (\\%) & (\\%) & (\\%) \\\\"],
        rows,
        "\\scriptsize\n\\setlength{\\tabcolsep}{2.5pt}",
    )


BIN_LABELS = {
    "n_min <= 36 (available)": "$\\leq 36$",
    "37-1,000": "37--1,000",
    "1,001-7,599": "1,001--7,599",
    ">= 7,600 (clip cap)": "$\\geq 7{,}600$ (clipping cap)",
}


def feasibility() -> str:
    rows = []
    for name, label in (("feasibility-predictiveness-robustad.json", "RobustAD"),
                        ("feasibility-predictiveness-aebad.json", "AeBAD-S")):
        payload = load(name)
        if rows:
            rows.append("\\addlinespace")
        for index, b in enumerate(payload["bins"]):
            res = b["resolution_coverage"]
            rnd = b["randomized_gated_coverage"]
            rows.append(
                " & ".join(
                    (
                        label if index == 0 else "",
                        BIN_LABELS[b["bin"]],
                        str(b["pairs"]),
                        f"{b['images']:,}",
                        str(b["domain_auc_ge_0_99_pairs"]),
                        "--" if res is None else f"{100 * res:.2f}",
                        str(b["strict_automatic"]),
                        "--" if rnd is None else f"{100 * rnd:.2f}",
                    )
                )
                + " \\\\"
            )
    corr = load("feasibility-predictiveness-robustad.json")["correlations"]
    caption = (
        "Label-free calibration-size check against the coverage realised later, target run--shift "
        "pairs binned by the median query's $n_{\\min}$. Resolution: share of images with finite "
        "ordinary and weighted thresholds; Strict: automatic decisions of the strict route; Rand.: "
        "coverage of the randomized gated route. RobustAD Spearman correlations: domain AUROC "
        f"vs.\\ $n_{{\\min}}$ ${corr['spearman_domain_auc_vs_n_min']:.2f}$, $n_{{\\min}}$ vs.\\ "
        f"resolution coverage ${corr['spearman_n_min_vs_resolution_coverage']:.2f}$. Available "
        "calibration images: 36 per RobustAD run, 104 per AeBAD-S run."
    )
    return table(
        "tab:s-feasibility",
        caption,
        "@{}ll rrr rrr@{}",
        ["Benchmark & Median $n_{\\min}$ & Pairs & Images & AUROC & Resolution & Strict & Rand. \\\\",
         " & & & & $\\geq 0.99$ & (\\%) & & (\\%) \\\\"],
        rows,
        "\\footnotesize",
    )


AEBAD_PROTOCOL_LABELS = {
    "split80_256": ("80\\% split (audit)", "$256$"),
    "full_256": ("All", "$256$"),
    "split80_256crop224": ("80\\% split", "$256 \\to 224$ crop"),
    "full_256crop224": ("All", "$256 \\to 224$ crop"),
}


def aebad_protocol() -> str:
    payload = load("aebad-patchcore-protocol-check.json")
    rows = []
    for name, (train, prep) in AEBAD_PROTOCOL_LABELS.items():
        v = payload["variants"][name]
        a = v["image_AUROC"]
        rows.append(
            " & ".join((train, str(v["train_images"]), prep,
                        *(f"{a[c]:.2f}" for c in ("same", "background", "illumination", "view"))))
            + " \\\\"
        )
    rows.append("\\addlinespace")
    rows.append("Benchmark paper & -- & -- & 75.2 & -- & 74.6 & -- \\\\")
    caption = (
        "AeBAD-S PatchCore protocol check, seed 42, image AUROC (\\%). The four combinations of "
        "training set (the 80\\% split used by the audit, or all training images) and preprocessing "
        "($256\\times256$ input, or resizing to $256\\times256$ followed by a $224\\times224$ center "
        "crop as in the official PatchCore code); all other detector settings are those of the audit. "
        "The last row gives the values reported for PatchCore in the benchmark paper for the two "
        "conditions quoted in Section~5.7."
    )
    return table(
        "tab:s-aebad-protocol",
        caption,
        "@{}lrl rrrr@{}",
        ["Training set & Images & Preprocessing & Same & Background & Illumination & View \\\\"],
        rows,
    )


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    outputs = {
        "s_run_records.tex": run_records(),
        "s_reproduction.tex": reproduction(),
        "s_density_ratio.tex": density_ratio(),
        "s_calibration_size.tex": calibration_size(),
        "s_gate_sensitivity_robustad.tex": gate_sensitivity("gate-sensitivity-robustad.json", "tab:s-gates-robustad", "RobustAD (30 runs)"),
        "s_gate_sensitivity_aebad.tex": gate_sensitivity("gate-sensitivity-aebad.json", "tab:s-gates-aebad", "AeBAD-S (6 runs)"),
        "s_density_free.tex": density_free(),
        "s_clipping.tex": score_clipping(),
        "s_negative_control.tex": negative_control(),
        "s_feasibility.tex": feasibility(),
        "s_aebad_protocol.tex": aebad_protocol(),
    }
    for name, text in outputs.items():
        (OUT / name).write_text(text, encoding="utf-8")
        print(OUT / name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
