#!/usr/bin/env python3
"""Density-ratio-free review gates as additional baselines.

The ShiftSafe route weights calibration by a density ratio and adds a global ESS
gate. The baselines here never estimate a density ratio: they keep ordinary
(unweighted) split-conformal thresholds and route to review by feature-space
distance alone.

* kNN gate: mean distance to the k = 5 nearest source images in the
  standardized 32-component PCA space, thresholded at the 0.95 quantile of the
  leave-self-out source distances (the stored ``support_review`` of the primary
  evaluation; recomputed and checked here).
* Mahalanobis gate: Mahalanobis distance to the source mean in the same PCA
  space (Ledoit-Wolf covariance), thresholded at the 0.95 quantile of the
  in-sample source distances.

Both gates are evaluated on a deterministic route (ordinary conformal
threshold; queries with an infinite threshold are reviewed) and on a
randomized route (ordinary randomized conformal p-values with the 256 uniforms
of the primary evaluation, so the randomization is shared with ShiftSafe).
ShiftSafe rows are read from the stored primary evaluation. Target shifts only,
pooled over runs.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.covariance import LedoitWolf
from sklearn.decomposition import PCA
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from shiftsafe_iad.calibration.conformal import randomized_weighted_conformal_p_values
from shiftsafe_iad.calibration.density_ratio import local_source_support


ALPHA = 0.05
QUANTILE = 0.95
NEIGHBORS = 5
PCA_COMPONENTS = 32
REPEATS = 256
GATES = ("no_gate", "knn", "mahalanobis", "shiftsafe")
ROUTES = ("deterministic", "randomized")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", action="append", type=Path, required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-markdown", type=Path, required=True)
    return parser.parse_args()


def load_npz(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as archive:
        return {name: archive[name] for name in archive.files}


def detector_name(run_id: str) -> str:
    return "PatchCore" if run_id.startswith("patchcore-") else "EfficientAD-S"


def mahalanobis_review(source: np.ndarray, target: np.ndarray) -> tuple[np.ndarray, float]:
    components = min(PCA_COMPONENTS, source.shape[1], len(source) - 1)
    transform = make_pipeline(StandardScaler(), PCA(n_components=components, random_state=0))
    source_projected = transform.fit_transform(source.astype(np.float64))
    target_projected = transform.transform(target.astype(np.float64))
    covariance = LedoitWolf().fit(source_projected)
    source_distance = np.sqrt(covariance.mahalanobis(source_projected))
    target_distance = np.sqrt(covariance.mahalanobis(target_projected))
    threshold = float(np.quantile(source_distance, QUANTILE))
    return target_distance > threshold, threshold


def deterministic_counts(
    labels: np.ndarray, scores: np.ndarray, thresholds: np.ndarray, review: np.ndarray
) -> dict[str, float]:
    automatic = ~review
    flagged = automatic & (scores > thresholds)
    return {
        "automatic_count": float(automatic.sum()),
        "false_alarm_count": float((flagged & (labels == 0)).sum()),
        "miss_count": float((automatic & ~flagged & (labels == 1)).sum()),
        "automatic_normal": float((automatic & (labels == 0)).sum()),
        "automatic_anomalous": float((automatic & (labels == 1)).sum()),
    }


def randomized_counts(
    labels: np.ndarray, flagged: np.ndarray, review: np.ndarray
) -> dict[str, float]:
    automatic = ~review[None, :]
    return {
        "automatic_count": float((~review).sum()),
        "false_alarm_count": float((flagged & automatic)[:, labels == 0].sum(axis=1).mean()),
        "miss_count": float((~flagged & automatic)[:, labels == 1].sum(axis=1).mean()),
        "automatic_normal": float((~review & (labels == 0)).sum()),
        "automatic_anomalous": float((~review & (labels == 1)).sum()),
    }


def stored_shiftsafe(shift: dict[str, Any], route: str) -> dict[str, float]:
    normal = int(shift["weighted_conformal_ess_support_gate"]["normal_images"])
    anomalous = int(shift["weighted_conformal_ess_support_gate"]["anomalous_images"])
    total = normal + anomalous
    if route == "deterministic":
        item = shift["weighted_conformal_ess_support_gate"]
        automatic = total - int(item["review_count"])
        return {
            "automatic_count": float(automatic),
            "false_alarm_count": float(item["false_alarm_count"]),
            "miss_count": float(item["miss_count"]),
            "automatic_anomalous": None,
        }
    item = shift["randomized_conformal_monte_carlo"]["weighted_matched_ess_support"]
    return {
        "automatic_count": float(item["automatic_coverage"]) * total,
        "false_alarm_count": float(item["false_alarm_rate_total_normal"]["mean"]) * normal,
        "miss_count": float(item["miss_rate_total_anomalous"]["mean"]) * anomalous,
        "automatic_anomalous": None,
    }


def main() -> int:
    args = parse_args()
    runs = sorted(
        {
            path.parent.parent.parent
            for root in args.root
            for path in root.glob("*/shiftsafe/mixed/result.json")
        }
    )
    if not runs:
        raise FileNotFoundError("No primary evaluations under the roots.")
    totals: dict[tuple[str, str, str], dict[str, float]] = defaultdict(lambda: defaultdict(float))
    review_rates: dict[tuple[str, str], list[float]] = defaultdict(list)
    run_ids = []
    for run in runs:
        primary = json.loads((run / "shiftsafe" / "mixed" / "result.json").read_text())
        if primary.get("status") != "complete" or primary.get("alpha") != ALPHA:
            raise ValueError(f"Unexpected primary evaluation in {run}")
        run_id = str(primary["run_id"])
        run_ids.append(run_id)
        detector = detector_name(run_id)
        seed = int(primary["randomized_conformal"]["base_seed"])
        source_all = load_npz(run / "embeddings" / "source-all.npz")
        calibration = load_npz(run / "embeddings" / "source-calibration.npz")
        calibration_scores = calibration["pred_score"].astype(np.float64)
        for shift in primary["shifts"]:
            shift_id = int(shift["shift"])
            if shift_id == 0:
                continue
            target = load_npz(run / "embeddings" / f"shift-{shift_id}.npz")
            decisions = load_npz(run / "shiftsafe" / "mixed" / f"shift-{shift_id}-decisions.npz")
            if not np.array_equal(target["image_path"], decisions["image_path"]):
                raise ValueError(f"Image order differs for {run_id} shift {shift_id}")
            labels = target["gt_label"].astype(np.int8)
            scores = target["pred_score"].astype(np.float64)
            ordinary_threshold = decisions["ordinary_threshold"].astype(np.float64)
            ordinary_review = ~np.isfinite(ordinary_threshold)

            knn = local_source_support(
                source_all["feature"],
                target["feature"],
                neighbors=NEIGHBORS,
                pca_components=PCA_COMPONENTS,
                support_quantile=QUANTILE,
            )
            knn_review = ~knn.supported
            if not np.array_equal(knn_review, decisions["support_review"]):
                raise ValueError(f"kNN gate does not reproduce stored support for {run_id} shift {shift_id}")
            maha_review, _ = mahalanobis_review(source_all["feature"], target["feature"])

            uniforms = np.random.default_rng(np.random.SeedSequence([seed, shift_id])).random(
                (REPEATS, len(scores))
            )
            randomized_p = np.asarray(
                [
                    randomized_weighted_conformal_p_values(
                        calibration_scores,
                        np.ones_like(calibration_scores),
                        scores,
                        np.ones(len(scores)),
                        row,
                    )
                    for row in uniforms
                ]
            )
            if not np.allclose(randomized_p[0], decisions["ordinary_randomized_p_value"], atol=1e-6):
                raise ValueError(f"Randomized p-values differ from stored ones for {run_id} shift {shift_id}")
            randomized_flagged = randomized_p <= ALPHA

            reviews = {
                "no_gate": np.zeros(len(labels), dtype=bool),
                "knn": knn_review,
                "mahalanobis": maha_review,
            }
            rows: dict[tuple[str, str], dict[str, float]] = {}
            for gate, review in reviews.items():
                rows[(gate, "deterministic")] = deterministic_counts(
                    labels, scores, ordinary_threshold, review | ordinary_review
                )
                rows[(gate, "randomized")] = randomized_counts(labels, randomized_flagged, review)
                review_rates[(gate, detector)].append(float(review.mean()))
            weighted_threshold = decisions["weighted_threshold"].astype(np.float64)
            strict = deterministic_counts(
                labels, scores, weighted_threshold, decisions["full_review"].astype(bool)
            )
            stored = stored_shiftsafe(shift, "deterministic")
            for key in ("automatic_count", "false_alarm_count", "miss_count"):
                if strict[key] != stored[key]:
                    raise ValueError(f"Strict route rebuild differs ({key}) for {run_id} shift {shift_id}")
            rows[("shiftsafe", "deterministic")] = strict
            gated_review = decisions["support_review"].astype(bool) | decisions["ess_review"].astype(bool)
            randomized = stored_shiftsafe(shift, "randomized")
            randomized["automatic_normal"] = float((~gated_review & (labels == 0)).sum())
            randomized["automatic_anomalous"] = float((~gated_review & (labels == 1)).sum())
            if abs(randomized["automatic_count"] - (~gated_review).sum()) > 1e-6:
                raise ValueError(f"Randomized gate mask differs for {run_id} shift {shift_id}")
            rows[("shiftsafe", "randomized")] = randomized
            for (gate, route), row in rows.items():
                for scope in ("all", detector):
                    total = totals[(scope, gate, route)]
                    total["num_images"] += len(labels)
                    total["normal_images"] += int((labels == 0).sum())
                    total["anomalous_images"] += int((labels == 1).sum())
                    total["shifts"] += 1
                    for key in (
                        "automatic_count",
                        "false_alarm_count",
                        "miss_count",
                        "automatic_normal",
                        "automatic_anomalous",
                    ):
                        total[key] += row[key]

    rows_out = []
    for (scope, gate, route), total in sorted(totals.items()):
        rows_out.append(
            {
                "scope": scope,
                "gate": gate,
                "route": route,
                "target_shift_runs": int(total["shifts"]),
                "target_images": int(total["num_images"]),
                "automatic_decisions": total["automatic_count"],
                "automatic_coverage": total["automatic_count"] / total["num_images"],
                "false_alarm_rate_total_normal": total["false_alarm_count"] / total["normal_images"],
                "miss_rate_total_anomalous": total["miss_count"] / total["anomalous_images"],
                "false_alarm_rate_auto_normal": (
                    total["false_alarm_count"] / total["automatic_normal"]
                    if total["automatic_normal"]
                    else None
                ),
                "miss_rate_auto_anomalous": (
                    total["miss_count"] / total["automatic_anomalous"]
                    if total["automatic_anomalous"]
                    else None
                ),
                "anomalous_share_of_automatic": (
                    total["automatic_anomalous"] / total["automatic_count"]
                    if total["automatic_count"]
                    else None
                ),
                "escape_per_automatic_decision": (
                    total["miss_count"] / total["automatic_count"]
                    if total["automatic_count"]
                    else None
                ),
            }
        )
    payload = {
        "artifact_type": "density_free_gate_baselines",
        "label": args.label,
        "run_count": len(run_ids),
        "runs": sorted(run_ids),
        "alpha": ALPHA,
        "support_quantile": QUANTILE,
        "neighbors": NEIGHBORS,
        "pca_components": PCA_COMPONENTS,
        "randomization_repeats": REPEATS,
        "checks": [
            "kNN gate reproduces the stored support_review on every shift",
            "repeat-0 ordinary randomized p-values match the stored ones",
        ],
        "gate_review_rate_mean": {
            f"{gate}|{detector}": float(np.mean(values))
            for (gate, detector), values in sorted(review_rates.items())
        },
        "rows": rows_out,
    }
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    args.output_markdown.write_text(markdown(payload), encoding="utf-8")
    print(f"Wrote {args.output_json} and {args.output_markdown}")
    return 0


GATE_NAMES = {
    "no_gate": "Ordinary conformal, no gate",
    "knn": "Ordinary conformal + kNN-distance gate",
    "mahalanobis": "Ordinary conformal + Mahalanobis gate",
    "shiftsafe": "ShiftSafe (weighted + ESS + support)",
}


def pct(value: float | None) -> str:
    return "-" if value is None else f"{100.0 * value:.2f}"


def markdown(payload: dict[str, Any]) -> str:
    lines = [
        f"# Density-Ratio-Free Review Gates ({payload['label']})",
        "",
        f"{payload['run_count']} runs, target shifts only, pooled. Coverage is the "
        "share of target images decided automatically; FAR and escape are over all "
        "normal and all anomalous target images; escape per automatic decision is "
        "missed defects divided by automatic decisions.",
    ]
    scopes = sorted({row["scope"] for row in payload["rows"]}, key=lambda s: (s != "all", s))
    for scope in scopes:
        for route in ROUTES:
            lines.extend(
                [
                    "",
                    f"## {scope}, {route} route",
                    "",
                    "| Gate | Automatic decisions | Coverage | FAR | Escape | FAR among automatic normals | Escape among automatic anomalies |",
                    "|---|---:|---:|---:|---:|---:|---:|",
                ]
            )
            for gate in GATES:
                row = next(
                    r
                    for r in payload["rows"]
                    if r["scope"] == scope and r["gate"] == gate and r["route"] == route
                )
                lines.append(
                    f"| {GATE_NAMES[gate]} | {row['automatic_decisions']:.1f} / "
                    f"{row['target_images']} | {pct(row['automatic_coverage'])} | "
                    f"{pct(row['false_alarm_rate_total_normal'])} | "
                    f"{pct(row['miss_rate_total_anomalous'])} | "
                    f"{pct(row['false_alarm_rate_auto_normal'])} | "
                    f"{pct(row['miss_rate_auto_anomalous'])} |"
                )
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
