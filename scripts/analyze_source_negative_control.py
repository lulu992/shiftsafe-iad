#!/usr/bin/env python3
"""Source-condition negative control for the review gates (re-review item 1).

The gates should not refuse automation when there is no shift. Two controls are
reported for every run.

1. Source test condition (RobustAD domain 0, AeBAD-S "same"). The stored
   primary evaluation already audits this split; its mixed pool contains the
   source test normals and the source test anomalies. The oracle-normal pool
   (target-normal images only) separates the contribution of the anomalies to
   the domain classifier from that of the normal source test images.
2. Exchangeable null. The source-normal images outside the calibration split
   are divided at random into a pseudo-source half and a pseudo-target half;
   the calibration images stay in the pseudo-source set. Pseudo-source and
   pseudo-target are exchangeable by construction, so the domain classifier
   should be near chance, n_min near 19, and the support gate should pass about
   95% of the pseudo-target images. The pipeline (cross-fitted density ratio,
   query-weighted threshold at the run's calibration size, ESS and kNN gates)
   is applied unchanged.

Outputs per detector and category: domain-classifier AUROC, ESS ratio and the
share of seeds failing the ESS gate, median n_min and the share of queries with
a finite weighted threshold, the share inside the support envelope, and the
coverage of the strict deterministic route, of the randomized gated route, and
of the ordinary kNN-distance gate, with errors where defined.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import importlib.util
import json
import math
from pathlib import Path
import sys
from typing import Any

import numpy as np

ALPHA = 0.05
CLIP = (0.05, 20.0)
PCA_COMPONENTS = 32
NEIGHBORS = 5
QUANTILE = 0.95
MIN_ESS = 0.30


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", action="append", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-markdown", type=Path, required=True)
    return parser.parse_args()


def load_module(name: str):
    path = Path(__file__).resolve().parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def detector_name(run_id: str) -> str:
    return "PatchCore" if run_id.startswith("patchcore-") else "EfficientAD-S"


def category_name(run_id: str) -> str:
    for category in ("metal_parts", "pcb", "piled_bags", "aebad_s"):
        if category in run_id:
            return category
    raise ValueError(run_id)


def ess_ratio(weights: np.ndarray) -> float:
    return float(weights.sum() ** 2 / np.square(weights).sum() / len(weights))


def stored_shift0(result: dict[str, Any]) -> dict[str, Any] | None:
    for shift in result["shifts"]:
        if int(shift["shift"]) == 0:
            return shift
    return None


def route_summary(shift: dict[str, Any]) -> dict[str, float]:
    strict = shift["weighted_conformal_ess_support_gate"]
    rand = shift["randomized_conformal_monte_carlo"]["weighted_matched_ess_support"]
    resolution = shift["weighted_conformal_matched_resolution"]
    ordinary = shift["ordinary_conformal"]
    n = int(strict["num_images"])
    return {
        "images": n,
        "normal_images": int(strict["normal_images"]),
        "anomalous_images": int(strict["anomalous_images"]),
        "domain_auc": float(shift["density_ratio"]["domain_auc"]),
        "ess_ratio": float(shift["density_ratio"]["calibration_ess_ratio"]),
        "ess_failure": bool(shift["support"]["global_ess_failure"]),
        "unsupported_rate": float(shift["support"]["unsupported_rate"]),
        "weighted_finite_share": float(resolution["automatic_coverage"]),
        "strict_automatic": n - int(strict["review_count"]),
        "strict_coverage": float(strict["automatic_coverage"]),
        "randomized_gated_coverage": float(rand["automatic_coverage"]),
        "randomized_gated_far_total": float(rand["false_alarm_rate_total_normal"]["mean"]),
        "randomized_gated_escape_total": float(rand["miss_rate_total_anomalous"]["mean"]),
        "ordinary_ungated_far": float(ordinary["false_alarm_rate_total_normal"]),
    }


def exchangeable_null(ev, density, run_dir: Path, seed: int) -> dict[str, float]:
    source_all = ev.load_npz(run_dir / "embeddings" / "source-all.npz")
    calibration = ev.load_npz(run_dir / "embeddings" / "source-calibration.npz")
    calibration_paths = {str(p) for p in calibration["image_path"]}
    paths = np.asarray([str(p) for p in source_all["image_path"]])
    is_cal = np.asarray([p in calibration_paths for p in paths])
    if is_cal.sum() != len(calibration_paths):
        raise RuntimeError(f"calibration images missing from source-all in {run_dir}")
    rest = np.flatnonzero(~is_cal)
    rng = np.random.default_rng(np.random.SeedSequence([seed, 90210]))
    pseudo_target_index = rng.permutation(rest)[: len(rest) // 2]
    pseudo_target = np.zeros(len(paths), dtype=bool)
    pseudo_target[pseudo_target_index] = True
    features = source_all["feature"]
    ratio = density.crossfit_density_ratio(
        features[~pseudo_target], features[pseudo_target],
        pca_components=PCA_COMPONENTS, weight_clip=CLIP, random_state=seed,
    )
    pseudo_source_paths = paths[~pseudo_target]
    weight_by_path = dict(zip(pseudo_source_paths, ratio.source_weights, strict=True))
    cal_weights = np.asarray([weight_by_path[str(p)] for p in calibration["image_path"]])
    n_cal = len(cal_weights)
    n_min = np.ceil((1 - ALPHA) / ALPHA * ratio.target_weights / cal_weights.mean() - 1e-9)
    finite = n_min <= n_cal
    support = density.local_source_support(
        features[~pseudo_target], features[pseudo_target],
        neighbors=NEIGHBORS, pca_components=PCA_COMPONENTS, support_quantile=QUANTILE,
    )
    ess = ess_ratio(cal_weights)
    strict = finite & support.supported & (ess >= MIN_ESS)
    return {
        "pseudo_source_images": int((~pseudo_target).sum()),
        "pseudo_target_images": int(pseudo_target.sum()),
        "calibration_images": n_cal,
        "domain_auc": float(ratio.domain_auc),
        "ess_ratio": ess,
        "ess_failure": bool(ess < MIN_ESS),
        "n_min_median": float(np.median(n_min)),
        "weighted_finite_share": float(finite.mean()),
        "supported_share": float(support.supported.mean()),
        "strict_coverage": float(strict.mean()),
    }


def mean(values: list[float]) -> float | None:
    return float(np.mean(values)) if values else None


def main() -> int:
    args = parse_args()
    ev = load_module("evaluate_shiftsafe")
    free = load_module("analyze_density_free_gates")
    from shiftsafe_iad.calibration import density_ratio as density

    per_run: list[dict[str, Any]] = []
    for root in args.root:
        for primary_path in sorted(root.glob("*/shiftsafe/mixed/result.json")):
            run_dir = primary_path.parent.parent.parent
            primary = json.loads(primary_path.read_text())
            if primary.get("status") != "complete" or float(primary["alpha"]) != ALPHA:
                continue
            run_id = str(primary["run_id"])
            seed = int(primary["randomized_conformal"]["base_seed"])
            shift0 = stored_shift0(primary)
            if shift0 is None:
                raise RuntimeError(f"no shift 0 in {primary_path}")
            row: dict[str, Any] = {
                "run_id": run_id,
                "detector": detector_name(run_id),
                "category": category_name(run_id),
                "seed": seed,
                "source_test_mixed": route_summary(shift0),
            }
            # n_min for the source test condition, recomputed as in evaluate_shiftsafe.py
            source_all = ev.load_npz(run_dir / "embeddings" / "source-all.npz")
            calibration = ev.load_npz(run_dir / "embeddings" / "source-calibration.npz")
            target = ev.load_npz(run_dir / "embeddings" / "shift-0.npz")
            ratio = density.crossfit_density_ratio(
                source_all["feature"], target["feature"],
                target_reference_mask=np.ones(len(target["gt_label"]), dtype=bool),
                pca_components=PCA_COMPONENTS, weight_clip=CLIP, random_state=seed,
            )
            cal_w = ev.calibration_weights_from_source(source_all, calibration, ratio.source_weights)
            n_min = np.ceil((1 - ALPHA) / ALPHA * ratio.target_weights / cal_w.mean() - 1e-9)
            n_cal = len(cal_w)
            stored_inf = int(shift0["support"]["infinite_weighted_threshold_count"])
            if int((n_min > n_cal).sum()) != stored_inf:
                raise RuntimeError(f"n_min rule does not reproduce shift-0 thresholds for {run_id}")
            labels = target["gt_label"].astype(np.int8)
            decisions = ev.load_npz(run_dir / "shiftsafe" / "mixed" / "shift-0-decisions.npz")
            support_review = decisions["support_review"].astype(bool)
            row["source_test_mixed"].update(
                {
                    "n_min_median": float(np.median(n_min)),
                    "n_min_median_normal": float(np.median(n_min[labels == 0])),
                    "n_min_median_anomalous": float(np.median(n_min[labels == 1])),
                    "unsupported_rate_normal": float(support_review[labels == 0].mean()),
                    "unsupported_rate_anomalous": float(support_review[labels == 1].mean()),
                }
            )
            # density-ratio-free kNN gate (ordinary thresholds) on the source test condition
            ordinary_threshold = decisions["ordinary_threshold"].astype(np.float64)
            scores = target["pred_score"].astype(np.float64)
            knn = free.deterministic_counts(labels, scores, ordinary_threshold,
                                            support_review | ~np.isfinite(ordinary_threshold))
            maha_review, _ = free.mahalanobis_review(source_all["feature"], target["feature"])
            maha = free.deterministic_counts(labels, scores, ordinary_threshold,
                                             maha_review | ~np.isfinite(ordinary_threshold))
            for name, counts in (("knn_gate", knn), ("mahalanobis_gate", maha)):
                row["source_test_mixed"][f"{name}_coverage"] = counts["automatic_count"] / len(labels)
                row["source_test_mixed"][f"{name}_far_auto"] = (
                    counts["false_alarm_count"] / counts["automatic_normal"] if counts["automatic_normal"] else None)
                row["source_test_mixed"][f"{name}_escape_auto"] = (
                    counts["miss_count"] / counts["automatic_anomalous"] if counts["automatic_anomalous"] else None)
            for mode, directory in (("oracle_normal", "oracle-normal"), ("prospective", "prospective-f50")):
                path = run_dir / "shiftsafe" / directory / "result.json"
                if path.is_file():
                    other = stored_shift0(json.loads(path.read_text()))
                    if other is not None:
                        row[f"source_test_{mode}"] = route_summary(other)
            row["exchangeable_null"] = exchangeable_null(ev, density, run_dir, seed)
            per_run.append(row)
            print(run_id, "AUC test", round(row["source_test_mixed"]["domain_auc"], 3),
                  "oracle", round(row.get("source_test_oracle_normal", {}).get("domain_auc", float("nan")), 3),
                  "null", round(row["exchangeable_null"]["domain_auc"], 3), flush=True)

    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in per_run:
        grouped[(row["detector"], row["category"])].append(row)
    summary = []
    for (detector, category), rows in sorted(grouped.items()):
        def collect(block: str, key: str) -> list[float]:
            return [float(r[block][key]) for r in rows if block in r and r[block].get(key) is not None]
        item: dict[str, Any] = {"detector": detector, "category": category, "runs": len(rows)}
        for block in ("source_test_mixed", "source_test_oracle_normal", "source_test_prospective", "exchangeable_null"):
            if not any(block in r for r in rows):
                continue
            keys = sorted({k for r in rows if block in r for k, v in r[block].items()
                           if isinstance(v, (int, float, bool)) or v is None})
            item[block] = {}
            for key in keys:
                values = collect(block, key)
                if not values:
                    item[block][key] = None
                elif key.startswith("n_min"):
                    item[block][key] = float(np.median(values))
                else:
                    item[block][key] = mean(values)
                if key == "domain_auc" and values:
                    item[block]["domain_auc_min"] = float(np.min(values))
                    item[block]["domain_auc_max"] = float(np.max(values))
        # pooled strict and randomized-gated counts on the source test condition
        st = [r["source_test_mixed"] for r in rows]
        item["source_test_mixed"]["strict_automatic_pooled"] = int(sum(s["strict_automatic"] for s in st))
        item["source_test_mixed"]["images_pooled"] = int(sum(s["images"] for s in st))
        summary.append(item)
    payload = {
        "artifact_type": "source_negative_control",
        "alpha": ALPHA,
        "weight_clip": list(CLIP),
        "min_ess_ratio": MIN_ESS,
        "checks": ["n_min rule reproduces the stored shift-0 finite/infinite thresholds in every run"],
        "runs": per_run,
        "summary": summary,
    }
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(payload, indent=2) + "\n")
    args.output_markdown.write_text(markdown(payload))
    print("wrote", args.output_json, args.output_markdown)
    return 0


def pct(value: float | None) -> str:
    return "-" if value is None else f"{100 * value:.1f}"


def markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# Source-condition negative control",
        "",
        "Means over seeds (n_min: median of per-run medians). Source test = RobustAD domain 0 / "
        "AeBAD-S same; mixed pool includes its anomalies, oracle pool its normals only. "
        "Exchangeable null = random half of the non-calibration source-normal images as pseudo-target.",
        "",
        "| Detector | Category | Control | Domain AUROC (min-max) | ESS ratio | ESS fail (seeds) | median n_min | finite at n_cal | supported | strict coverage | rand.+gates coverage | rand.+gates escape | ordinary FAR (ungated) |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for item in payload["summary"]:
        for block, label in (("source_test_mixed", "source test, mixed"),
                             ("source_test_oracle_normal", "source test, oracle-normal"),
                             ("source_test_prospective", "source test, prospective"),
                             ("exchangeable_null", "exchangeable null")):
            b = item.get(block)
            if not b:
                continue
            supported = b.get("supported_share")
            if supported is None and b.get("unsupported_rate") is not None:
                supported = 1 - b["unsupported_rate"]
            lines.append(
                f"| {item['detector']} | {item['category']} | {label} | "
                f"{b['domain_auc']:.3f} ({b['domain_auc_min']:.3f}-{b['domain_auc_max']:.3f}) | "
                f"{b['ess_ratio']:.2f} | {pct(b.get('ess_failure'))} | "
                f"{b.get('n_min_median', float('nan')):.0f} | {pct(b.get('weighted_finite_share'))} | "
                f"{pct(supported)} | {pct(b.get('strict_coverage'))} | "
                f"{pct(b.get('randomized_gated_coverage'))} | {pct(b.get('randomized_gated_escape_total'))} | "
                f"{pct(b.get('ordinary_ungated_far'))} |"
            )
    lines += ["", "## Source test condition, extra diagnostics (mixed pool)", "",
              "| Detector | Category | anomalous share | n_min normal | n_min anomalous | unsupported normal | unsupported anomalous | kNN gate cov. | kNN FAR auto | kNN escape auto | Maha cov. | strict auto / images |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for item in payload["summary"]:
        b = item["source_test_mixed"]
        share = b["anomalous_images"] / b["images"]
        lines.append(
            f"| {item['detector']} | {item['category']} | {pct(share)} | {b['n_min_median_normal']:.0f} | "
            f"{b['n_min_median_anomalous']:.0f} | {pct(b['unsupported_rate_normal'])} | "
            f"{pct(b['unsupported_rate_anomalous'])} | {pct(b['knn_gate_coverage'])} | "
            f"{pct(b.get('knn_gate_far_auto'))} | {pct(b.get('knn_gate_escape_auto'))} | "
            f"{pct(b['mahalanobis_gate_coverage'])} | {b['strict_automatic_pooled']} / {b['images_pooled']} |"
        )
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
