#!/usr/bin/env python3
"""Predictive value of the label-free calibration-size check, and conditional
errors of the Table 5 decision rules (re-review items 3 and 6).

Part 1. For every target run-shift pair, the median query's n_min
(analyze_calibration_size.py) and the domain-classifier AUROC are computed
before any label is used. They are compared with what the audit later
realises: coverage under the resolution mask, coverage of the strict route,
coverage of the randomized gated route, and where the 12 strict automatic
decisions fall. Pairs are binned by median n_min relative to the available
calibration size.

Part 2. For the five decision rules of Table 5, pooled over seeds and target
shifts, the conditional-on-automatic false-alarm rate (false alarms among
automatically decided normal images) and defect escape (misses among
automatically decided anomalous images). Deterministic rules are rebuilt from
the stored per-image decisions; randomized rules use the stored Monte Carlo
means (the gated automatic set does not depend on the draw).
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import spearmanr

BINS = ((0, 36, "n_min <= 36 (available)"), (37, 1000, "37-1,000"),
        (1001, 7599, "1,001-7,599"), (7600, 10**9, ">= 7,600 (clip cap)"))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", action="append", type=Path, required=True)
    parser.add_argument("--calibration-size", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-markdown", type=Path, required=True)
    return parser.parse_args()


def load_npz(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as archive:
        return {name: archive[name] for name in archive.files}


def detector_name(run_id: str) -> str:
    return "PatchCore" if run_id.startswith("patchcore-") else "EfficientAD-S"


def category_name(run_id: str) -> str:
    for category in ("metal_parts", "pcb", "piled_bags", "aebad_s"):
        if category in run_id:
            return category
    raise ValueError(run_id)


def main() -> int:
    args = parse_args()
    size_rows = json.loads(args.calibration_size.read_text())["rows"]
    n_min = {(r["run_id"], int(r["shift"])): r for r in size_rows}
    pairs: list[dict[str, Any]] = []
    cond: dict[tuple[str, str, str], dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for root in args.root:
        for path in sorted(root.glob("*/shiftsafe/mixed/result.json")):
            run_dir = path.parent.parent.parent
            result = json.loads(path.read_text())
            run_id = str(result["run_id"])
            det, cat = detector_name(run_id), category_name(run_id)
            for shift in result["shifts"]:
                sid = int(shift["shift"])
                if sid == 0:
                    continue
                size = n_min[(run_id, sid)]
                strict = shift["weighted_conformal_ess_support_gate"]
                n = int(strict["num_images"])
                rand = shift["randomized_conformal_monte_carlo"]["weighted_matched_ess_support"]
                pairs.append({
                    "run_id": run_id, "detector": det, "category": cat, "shift": sid,
                    "domain_auc": float(shift["density_ratio"]["domain_auc"]),
                    "n_calibration": int(size["n_calibration"]),
                    "n_min_median": float(size["n_min_median"]),
                    "predicted_finite_share": float(size["finite_share_at"][str(size["n_calibration"])]),
                    "images": n,
                    "resolution_coverage": float(shift["weighted_conformal_matched_resolution"]["automatic_coverage"]),
                    "strict_automatic": n - int(strict["review_count"]),
                    "randomized_gated_coverage": float(rand["automatic_coverage"]),
                })
                # conditional errors, deterministic rules from per-image decisions
                d = load_npz(run_dir / "shiftsafe" / "mixed" / f"shift-{sid}-decisions.npz")
                labels = d["gt_label"].astype(np.int8)
                scores = d["pred_score"].astype(np.float64)
                rules = {
                    "ordinary_conformal_matched_resolution": (d["ordinary_threshold"], d["common_resolution_review"]),
                    "weighted_conformal_matched_resolution": (d["weighted_threshold"], d["common_resolution_review"]),
                    "weighted_conformal_ess_support_gate": (d["weighted_threshold"], d["full_review"]),
                }
                for rule, (threshold, review) in rules.items():
                    auto = ~review.astype(bool)
                    flagged = auto & (scores > threshold.astype(np.float64))
                    c = cond[(det, cat, rule)]
                    c["auto_normal"] += float((auto & (labels == 0)).sum())
                    c["auto_anomalous"] += float((auto & (labels == 1)).sum())
                    c["false_alarms"] += float((flagged & (labels == 0)).sum())
                    c["misses"] += float((auto & ~flagged & (labels == 1)).sum())
                mc = shift["randomized_conformal_monte_carlo"]
                n0 = int(strict["normal_images"])
                n1 = int(strict["anomalous_images"])
                for rule, key in (("weighted_conformal_randomized_monte_carlo", "weighted"),
                                  ("weighted_randomized_matched_ess_support", "weighted_matched_ess_support")):
                    item = mc[key]
                    c = cond[(det, cat, rule)]
                    c["auto_normal"] += float(item["automatic_normal_coverage"]["mean"]) * n0
                    c["auto_anomalous"] += float(item["automatic_anomalous_coverage"]["mean"]) * n1
                    c["false_alarms"] += float(item["false_alarm_rate_total_normal"]["mean"]) * n0
                    c["misses"] += float(item["miss_rate_total_anomalous"]["mean"]) * n1

    # Part 1 summary
    def bin_of(value: float) -> str:
        for low, high, label in BINS:
            if low <= value <= high:
                return label
        raise ValueError(value)

    by_bin: dict[str, dict[str, float]] = {label: defaultdict(float) for *_, label in BINS}
    for p in pairs:
        b = by_bin[bin_of(p["n_min_median"])]
        b["pairs"] += 1
        b["images"] += p["images"]
        b["strict_automatic"] += p["strict_automatic"]
        b["resolution_automatic"] += p["resolution_coverage"] * p["images"]
        b["randomized_gated_automatic"] += p["randomized_gated_coverage"] * p["images"]
        b["auc_ge_099"] += float(p["domain_auc"] >= 0.99)
    bins_out = []
    for *_, label in BINS:
        b = by_bin[label]
        bins_out.append({
            "bin": label, "pairs": int(b["pairs"]), "images": int(b["images"]),
            "domain_auc_ge_0_99_pairs": int(b["auc_ge_099"]),
            "strict_automatic": int(b["strict_automatic"]),
            "resolution_coverage": b["resolution_automatic"] / b["images"] if b["images"] else None,
            "randomized_gated_coverage": b["randomized_gated_automatic"] / b["images"] if b["images"] else None,
        })
    nm = np.array([p["n_min_median"] for p in pairs])
    auc = np.array([p["domain_auc"] for p in pairs])
    res = np.array([p["resolution_coverage"] for p in pairs])
    rnd = np.array([p["randomized_gated_coverage"] for p in pairs])
    strict_pairs = [p for p in pairs if p["strict_automatic"] > 0]
    correlations = {
        "spearman_domain_auc_vs_n_min": float(spearmanr(auc, nm).statistic),
        "spearman_n_min_vs_resolution_coverage": float(spearmanr(nm, res).statistic),
        "spearman_n_min_vs_randomized_gated_coverage": float(spearmanr(nm, rnd).statistic),
        "spearman_domain_auc_vs_resolution_coverage": float(spearmanr(auc, res).statistic),
    }
    cond_out = []
    for (det, cat, rule), c in sorted(cond.items()):
        cond_out.append({
            "detector": det, "category": cat, "method": rule,
            "auto_normal": c["auto_normal"], "auto_anomalous": c["auto_anomalous"],
            "far_auto": c["false_alarms"] / c["auto_normal"] if c["auto_normal"] else None,
            "escape_auto": c["misses"] / c["auto_anomalous"] if c["auto_anomalous"] else None,
        })
    payload = {
        "artifact_type": "feasibility_predictiveness",
        "target_pairs": len(pairs),
        "bins": bins_out,
        "correlations": correlations,
        "strict_automatic_pairs": [
            {k: p[k] for k in ("run_id", "shift", "n_min_median", "domain_auc", "strict_automatic",
                               "predicted_finite_share", "resolution_coverage")} for p in strict_pairs],
        "pairs": pairs,
        "conditional_errors": cond_out,
    }
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(payload, indent=2) + "\n")
    lines = ["# Label-free feasibility check vs realised coverage", "",
             f"{len(pairs)} target run-shift pairs.", "",
             "| median n_min bin | pairs | images | pairs with domain AUROC >= 0.99 | resolution-mask coverage | strict automatic | randomized+gates coverage |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for b in bins_out:
        f = lambda v: "-" if v is None else f"{100 * v:.2f}"
        lines.append(f"| {b['bin']} | {b['pairs']} | {b['images']} | {b['domain_auc_ge_0_99_pairs']} | "
                     f"{f(b['resolution_coverage'])} | {b['strict_automatic']} | {f(b['randomized_gated_coverage'])} |")
    lines += ["", "Spearman: " + ", ".join(f"{k} = {v:.3f}" for k, v in correlations.items()), "",
              "Pairs with strict automatic decisions:", ""]
    for p in payload["strict_automatic_pairs"]:
        lines.append(f"- {p['run_id']} shift {p['shift']}: {p['strict_automatic']} auto, median n_min "
                     f"{p['n_min_median']:.0f}, domain AUROC {p['domain_auc']:.3f}, predicted finite share "
                     f"{100 * p['predicted_finite_share']:.1f}%")
    lines += ["", "# Conditional-on-automatic errors (pooled over seeds and target shifts)", "",
              "| Detector | Category | Rule | auto normals | auto anomalies | FAR among auto normals | escape among auto anomalies |",
              "|---|---|---|---:|---:|---:|---:|"]
    for c in cond_out:
        f = lambda v: "-" if v is None else f"{100 * v:.1f}"
        lines.append(f"| {c['detector']} | {c['category']} | {c['method']} | {c['auto_normal']:.1f} | "
                     f"{c['auto_anomalous']:.1f} | {f(c['far_auto'])} | {f(c['escape_auto'])} |")
    args.output_markdown.write_text("\n".join(lines) + "\n")
    print("wrote", args.output_json, args.output_markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
