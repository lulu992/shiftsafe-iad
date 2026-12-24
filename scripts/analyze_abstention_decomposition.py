#!/usr/bin/env python3
"""Decompose the review (abstention) burden of the deterministic compound route.

For every target image of every primary mixed-pool run this script records why
the strict route sends it to review and what each cause depends on:

* finite resolution: the query-weighted threshold is infinite.  The smallest
  calibration set with the same weight profile that would make it finite is
  n_min = ceil((1 - alpha) / alpha * w* / mean(w_cal)) (see
  analyze_calibration_size.py).  Resolution failures are split by n_min into
  those a calibration set of 104 images (the AeBAD-S size) or of 1,000 images
  would remove and those whose requirement is set by the clipping range
  (query weight at the upper clip and every calibration weight at the lower
  clip, n_min = 7,600 at the primary clip [0.05, 20]);
* weight clipping: the query weight is at the upper clip, or every calibration
  weight is at the lower clip, which makes the calibration ESS ratio exactly 1;
* the global ESS gate: the calibration ESS ratio is below 0.30 for the run and
  shift;
* local support: the image lies outside the source k-nearest-neighbour envelope.

It also reports the mutually exclusive partition of the three review reasons
and counterfactual automatic coverage when one cause is removed, keeping the
others and the stored decisions unchanged.  The counterfactuals for larger
calibration sets keep the calibration weight profile, and therefore the ESS
ratio, fixed; they describe the resolution component only.

Counts are pooled over seeds and named target shifts (shift > 0).  The script
re-derives the density ratio exactly as evaluate_shiftsafe.py does and checks
that n_min > n reproduces every stored infinite threshold.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any

import numpy as np


CAL_SIZES = (104, 1000)
EXCLUSIVE = (
    "automatic",
    "resolution_only",
    "support_only",
    "ess_only",
    "resolution_support",
    "resolution_ess",
    "ess_support",
    "all_three",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", action="append", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-markdown", type=Path, required=True)
    return parser.parse_args()


def load_evaluator():
    path = Path(__file__).resolve().parent / "evaluate_shiftsafe.py"
    spec = importlib.util.spec_from_file_location("evaluate_shiftsafe", path)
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


def raw_clip_status(source, target, reference_mask, pca_components, weight_clip, seed):
    """Raw clipped weights of crossfit_density_ratio (before stabilisation)."""
    from sklearn.decomposition import PCA
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedKFold
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    source = np.asarray(source, dtype=np.float64)
    target = np.asarray(target, dtype=np.float64)
    reference_mask = np.asarray(reference_mask, dtype=bool)
    target_reference = target[reference_mask]
    features = np.concatenate((source, target_reference), axis=0)
    labels = np.concatenate((np.zeros(len(source), np.int8), np.ones(len(target_reference), np.int8)))
    probabilities = np.empty(len(features), dtype=np.float64)
    excluded = ~reference_mask
    excluded_p = np.zeros(int(excluded.sum()), dtype=np.float64)
    splitter = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    for train_index, heldout_index in splitter.split(features, labels):
        k = min(pca_components, features.shape[1], len(train_index) - 2)
        pipe = make_pipeline(StandardScaler(), PCA(n_components=k, random_state=seed),
                             LogisticRegression(C=1.0, max_iter=2000, random_state=seed))
        pipe.fit(features[train_index], labels[train_index])
        probabilities[heldout_index] = pipe.predict_proba(features[heldout_index])[:, 1]
        if excluded.any():
            excluded_p += pipe.predict_proba(target[excluded])[:, 1]
    target_p = np.empty(len(target), dtype=np.float64)
    target_p[reference_mask] = probabilities[len(source):]
    if excluded.any():
        target_p[excluded] = excluded_p / 5
    eps = 1e-6
    probabilities = np.clip(probabilities, eps, 1 - eps)
    target_p = np.clip(target_p, eps, 1 - eps)
    prior = len(source) / len(target_reference)
    lo, hi = weight_clip
    raw_source = np.clip(probabilities[: len(source)] / (1 - probabilities[: len(source)]) * prior, lo, hi)
    raw_target = np.clip(target_p / (1 - target_p) * prior, lo, hi)
    return raw_source, raw_target


def new_counter() -> dict[str, float]:
    keys = [
        "images", "run_shift_rows", "resolution", "support", "ess",
        "ess_blind_images", "ess_blind_rows", "query_upper_clip",
        "resolution_capped", "resolution_query_upper_clip",
        *(f"resolution_fixed_by_n{n}" for n in CAL_SIZES),
        "coverage_without_resolution", "coverage_without_support",
        "coverage_without_ess",
        *(f"coverage_at_n{n}" for n in CAL_SIZES),
        *EXCLUSIVE,
    ]
    return {key: 0 for key in keys}


def main() -> int:
    args = parse_args()
    ev = load_evaluator()
    from shiftsafe_iad.calibration.density_ratio import crossfit_density_ratio

    groups: dict[tuple[str, str], dict[str, float]] = defaultdict(new_counter)
    mismatches = 0
    checked = 0
    for root in args.root:
        for primary in sorted(root.glob("*/shiftsafe/mixed/result.json")):
            run_dir = primary.parent.parent.parent
            payload = json.loads(primary.read_text(encoding="utf-8"))
            if payload.get("status") != "complete":
                continue
            alpha = float(payload["alpha"])
            clip_low, clip_high = (float(v) for v in payload["weight_clip"])
            seed = int(payload["randomized_conformal"]["base_seed"])
            embedding_root = run_dir / "embeddings"
            source_all = ev.load_npz(embedding_root / "source-all.npz")
            source_calibration = ev.load_npz(embedding_root / "source-calibration.npz")
            n_cal = len(source_calibration["pred_score"])
            key = (detector_name(payload["run_id"]), category_name(payload["run_id"]))
            for shift_payload in payload["shifts"]:
                shift = int(shift_payload["shift"])
                if shift == 0:
                    continue
                target = ev.load_npz(embedding_root / f"shift-{shift}.npz")
                mask = ev.select_target_reference(target, "mixed", 0.5)
                ratio = crossfit_density_ratio(
                    source_all["feature"], target["feature"], target_reference_mask=mask,
                    pca_components=int(payload["pca_components"]),
                    weight_clip=(clip_low, clip_high),
                    random_state=seed,
                )
                calibration_weights = ev.calibration_weights_from_source(
                    source_all, source_calibration, ratio.source_weights
                )
                decisions = np.load(
                    run_dir / "shiftsafe" / "mixed" / f"shift-{shift}-decisions.npz",
                    allow_pickle=True,
                )
                if not np.array_equal(
                    decisions["image_path"].astype(str), target["image_path"].astype(str)
                ):
                    raise RuntimeError(f"image order differs: {primary} shift {shift}")
                weighted_infinite = ~np.isfinite(decisions["weighted_threshold"])
                ordinary_infinite = ~np.isfinite(decisions["ordinary_threshold"])
                resolution = weighted_infinite | ordinary_infinite
                support = decisions["support_review"].astype(bool)
                ess = decisions["ess_review"].astype(bool)
                full = decisions["full_review"].astype(bool)
                if not np.array_equal(full, resolution | support | ess):
                    raise RuntimeError(f"review union differs: {primary} shift {shift}")

                mean_weight = float(np.mean(calibration_weights))
                n_min = np.ceil(
                    (1 - alpha) / alpha * ratio.target_weights / mean_weight - 1e-9
                )
                checked += 1
                mismatches += int(not np.array_equal(n_min > n_cal, weighted_infinite))

                # Clip status: raw weights are clipped to [clip_low, clip_high]
                # and divided by the mean s of the clipped raw source weights.
                # raw_clip_status() re-derives the raw clipped weights with the
                # same folds and checks that dividing by s reproduces the
                # stabilised weights used by the evaluator.
                raw_source, raw_target = raw_clip_status(
                    source_all["feature"], target["feature"], mask,
                    int(payload["pca_components"]), (clip_low, clip_high), seed,
                )
                s = float(raw_source.mean())
                if not (np.allclose(raw_source / s, ratio.source_weights, rtol=1e-8)
                        and np.allclose(raw_target / s, ratio.target_weights, rtol=1e-8)):
                    raise RuntimeError(f"raw weights do not reproduce stabilised weights: {primary} shift {shift}")
                upper = clip_high / s
                lower = clip_low / s
                query_upper = np.isclose(ratio.target_weights, upper, rtol=1e-9, atol=0)
                cal_all_lower = bool(np.allclose(calibration_weights, lower, rtol=1e-9, atol=0))
                cal_equal = bool(np.allclose(calibration_weights, calibration_weights[0], rtol=1e-12, atol=0))

                g = groups[key]
                n = len(resolution)
                g["images"] += n
                g["run_shift_rows"] += 1
                g["resolution"] += int(resolution.sum())
                g["support"] += int(support.sum())
                g["ess"] += int(ess.sum())
                if cal_equal:
                    g["ess_blind_images"] += n
                    g["ess_blind_rows"] += 1
                g["query_upper_clip"] += int(query_upper.sum())
                capped = resolution & query_upper & cal_all_lower
                g["resolution_capped"] += int(capped.sum())
                g["resolution_query_upper_clip"] += int((resolution & query_upper).sum())
                for size in CAL_SIZES:
                    g[f"resolution_fixed_by_n{size}"] += int((resolution & (n_min <= size)).sum())
                    still = (n_min > size) | ordinary_infinite
                    g[f"coverage_at_n{size}"] += int((~(still | support | ess)).sum())
                g["coverage_without_resolution"] += int((~(support | ess)).sum())
                g["coverage_without_support"] += int((~(resolution | ess)).sum())
                g["coverage_without_ess"] += int((~(resolution | support)).sum())
                r, su, e = resolution, support, ess
                g["automatic"] += int((~(r | su | e)).sum())
                g["resolution_only"] += int((r & ~su & ~e).sum())
                g["support_only"] += int((~r & su & ~e).sum())
                g["ess_only"] += int((~r & ~su & e).sum())
                g["resolution_support"] += int((r & su & ~e).sum())
                g["resolution_ess"] += int((r & ~su & e).sum())
                g["ess_support"] += int((~r & su & e).sum())
                g["all_three"] += int((r & su & e).sum())

    overall = new_counter()
    for counter in groups.values():
        for k, v in counter.items():
            overall[k] += v

    def rates(counter: dict[str, float]) -> dict[str, Any]:
        n = counter["images"]
        res = counter["resolution"]
        out: dict[str, Any] = {"counts": dict(counter)}
        out["rates"] = {
            k: (v / n if n else None)
            for k, v in counter.items()
            if k not in ("images", "run_shift_rows", "ess_blind_rows")
        }
        out["share_of_resolution_failures"] = {
            k: (counter[k] / res if res else None)
            for k in ("resolution_capped", "resolution_query_upper_clip",
                      *(f"resolution_fixed_by_n{s}" for s in CAL_SIZES))
        }
        return out

    result = {
        "artifact_type": "abstention_decomposition",
        "route": "deterministic compound (resolution OR ESS OR local support)",
        "aggregation": "images pooled over seeds and named target shifts (shift > 0)",
        "calibration_sizes": list(CAL_SIZES),
        "rows_checked": checked,
        "rows_where_rule_disagrees_with_stored_thresholds": mismatches,
        "groups": [
            {"detector": d, "category": c, **rates(counter)}
            for (d, c), counter in sorted(groups.items())
        ],
        "overall": rates(overall),
    }
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    pct = lambda x: "—" if x is None else f"{100 * x:.1f}%"  # noqa: E731
    lines = [
        "# Abstention decomposition of the deterministic compound route",
        "",
        f"Rule check: {checked} run-shift rows, {mismatches} disagreements.",
        "",
        "| Detector | Category | Images | Auto | Resolution | of which n<=104 | of which n<=1000 "
        "| of which clip-capped | Query at upper clip | ESS gate | ESS blind | Support "
        "| Cov. w/o resolution | Cov. w/o support | Cov. w/o ESS | Cov. n=104 | Cov. n=1000 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for item in [*result["groups"], {"detector": "All", "category": "all", **result["overall"]}]:
        r = item["rates"]
        s = item["share_of_resolution_failures"]
        lines.append(
            f"| {item['detector']} | {item['category']} | {item['counts']['images']} | "
            f"{pct(r['automatic'])} | {pct(r['resolution'])} | {pct(s['resolution_fixed_by_n104'])} | "
            f"{pct(s['resolution_fixed_by_n1000'])} | {pct(s['resolution_capped'])} | "
            f"{pct(r['query_upper_clip'])} | {pct(r['ess'])} | {pct(r['ess_blind_images'])} | "
            f"{pct(r['support'])} | {pct(r['coverage_without_resolution'])} | "
            f"{pct(r['coverage_without_support'])} | {pct(r['coverage_without_ess'])} | "
            f"{pct(r['coverage_at_n104'])} | {pct(r['coverage_at_n1000'])} |"
        )
    lines += ["", "Exclusive partition (share of target images):", "",
              "| Detector | Category | " + " | ".join(EXCLUSIVE) + " |",
              "|---|---|" + "---:|" * len(EXCLUSIVE)]
    for item in [*result["groups"], {"detector": "All", "category": "all", **result["overall"]}]:
        r = item["rates"]
        lines.append(f"| {item['detector']} | {item['category']} | "
                     + " | ".join(pct(r[k]) for k in EXCLUSIVE) + " |")
    args.output_markdown.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"rows={checked} disagreements={mismatches}")
    return 0 if mismatches == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
