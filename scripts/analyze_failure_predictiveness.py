#!/usr/bin/env python3
"""Test whether support diagnostics predict ungated calibration failures."""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
from typing import Any

import numpy as np


PREDICTORS = (
    "ess_ratio",
    "unsupported_rate",
    "domain_auc",
    "weighted_resolution_failure_rate",
)
OUTCOMES = (
    "target_image_auroc",
    "ungated_population_far",
    "ungated_defect_escape",
    "ungated_balanced_error_exposure",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", action="append", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-markdown", type=Path, required=True)
    parser.add_argument("--bootstrap-replicates", type=int, default=10_000)
    parser.add_argument("--seed", type=int, default=20260719)
    return parser.parse_args()


def detector_name(run_id: str) -> str:
    if run_id.startswith("patchcore-"):
        return "PatchCore"
    if run_id.startswith("efficientad-"):
        return "EfficientAD-S"
    raise ValueError(f"Cannot infer detector from run_id: {run_id}")


def category_name(run_id: str) -> str:
    for category in ("metal_parts", "pcb", "piled_bags", "aebad_s"):
        if category in run_id:
            return category
    raise ValueError(f"Cannot infer category from run_id: {run_id}")


def find_results(roots: list[Path]) -> list[Path]:
    return sorted(
        {
            path.resolve()
            for root in roots
            for path in root.rglob("result.json")
            if path.parent.name == "mixed" and path.parent.parent.name == "shiftsafe"
        }
    )


def average_tie_ranks(values: np.ndarray) -> np.ndarray:
    order = np.argsort(values, kind="stable")
    sorted_values = values[order]
    ranks = np.empty(len(values), dtype=np.float64)
    start = 0
    while start < len(values):
        stop = start + 1
        while stop < len(values) and sorted_values[stop] == sorted_values[start]:
            stop += 1
        ranks[order[start:stop]] = 0.5 * (start + stop - 1) + 1.0
        start = stop
    return ranks


def spearman(x: np.ndarray, y: np.ndarray) -> float | None:
    if len(x) < 3 or len(x) != len(y):
        return None
    x_rank = average_tie_ranks(np.asarray(x, dtype=np.float64))
    y_rank = average_tie_ranks(np.asarray(y, dtype=np.float64))
    if np.std(x_rank) == 0 or np.std(y_rank) == 0:
        return None
    return float(np.corrcoef(x_rank, y_rank)[0, 1])


def bootstrap_correlation(
    rows: list[dict[str, Any]],
    predictor: str,
    outcome: str,
    replicates: int,
    generator: np.random.Generator,
) -> dict[str, Any]:
    point = spearman(
        np.asarray([row[predictor] for row in rows]),
        np.asarray([row[outcome] for row in rows]),
    )
    by_run: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_run[row["run_id"]].append(row)
    run_ids = sorted(by_run)
    draws = []
    if point is not None and len(run_ids) >= 2:
        for _ in range(replicates):
            sampled = generator.choice(run_ids, size=len(run_ids), replace=True)
            sample_rows = [row for run_id in sampled for row in by_run[str(run_id)]]
            value = spearman(
                np.asarray([row[predictor] for row in sample_rows]),
                np.asarray([row[outcome] for row in sample_rows]),
            )
            if value is not None:
                draws.append(value)
    return {
        "predictor": predictor,
        "outcome": outcome,
        "n_shift_rows": len(rows),
        "n_run_clusters": len(run_ids),
        "spearman_rho": point,
        "cluster_bootstrap_valid_replicates": len(draws),
        "cluster_bootstrap_95_percentile_ci": (
            None
            if not draws
            else [
                float(np.quantile(draws, 0.025)),
                float(np.quantile(draws, 0.975)),
            ]
        ),
    }


def extract_rows(paths: list[Path]) -> list[dict[str, Any]]:
    rows = []
    for path in paths:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if payload.get("status") != "complete" or payload.get("analysis_tag") not in (
            None,
            "",
        ):
            continue
        if payload.get("target_pool_mode") != "mixed":
            continue
        run_id = str(payload["run_id"])
        detector = detector_name(run_id)
        category = category_name(run_id)
        seed = int(payload["randomized_conformal"]["base_seed"])
        for shift in payload["shifts"]:
            if int(shift["shift"]) == 0:
                continue
            randomized = shift["randomized_conformal_monte_carlo"]
            weighted = randomized["weighted"]
            full_gate = randomized["weighted_matched_ess_support"]
            far = float(weighted["false_alarm_rate_total_normal"]["mean"])
            escape = float(weighted["miss_rate_total_anomalous"]["mean"])
            num_images = int(shift["weighted_conformal"]["num_images"])
            rows.append(
                {
                    "result_path": str(path),
                    "run_id": run_id,
                    "detector": detector,
                    "category": category,
                    "seed": seed,
                    "shift": int(shift["shift"]),
                    "ess_ratio": float(
                        shift["density_ratio"]["calibration_ess_ratio"]
                    ),
                    "unsupported_rate": float(shift["support"]["unsupported_rate"]),
                    "domain_auc": float(shift["density_ratio"]["domain_auc"]),
                    "weighted_resolution_failure_rate": float(
                        shift["support"]["infinite_weighted_threshold_count"]
                        / num_images
                    ),
                    "target_image_auroc": float(shift["image_auroc"]),
                    "ungated_population_far": far,
                    "ungated_defect_escape": escape,
                    "ungated_balanced_error_exposure": 0.5 * (far + escape),
                    "full_gate_automatic_coverage": float(
                        full_gate["automatic_coverage"]
                    ),
                }
            )
    return rows


def group_summary(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    output = []
    for label, selected in (
        ("some_automatic_coverage", [row for row in rows if row["full_gate_automatic_coverage"] > 0]),
        ("full_review", [row for row in rows if row["full_gate_automatic_coverage"] == 0]),
    ):
        output.append(
            {
                "group": label,
                "n_shift_rows": len(selected),
                **{
                    name: (
                        None
                        if not selected
                        else float(np.mean([row[name] for row in selected]))
                    )
                    for name in (
                        "target_image_auroc",
                        "ess_ratio",
                        "unsupported_rate",
                        "ungated_population_far",
                        "ungated_defect_escape",
                        "ungated_balanced_error_exposure",
                    )
                },
            }
        )
    return output


def format_ci(item: dict[str, Any]) -> str:
    rho = item["spearman_rho"]
    interval = item["cluster_bootstrap_95_percentile_ci"]
    if rho is None:
        return "NA"
    if interval is None:
        return f"{rho:.3f}"
    return f"{rho:.3f} [{interval[0]:.3f}, {interval[1]:.3f}]"


def markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# Failure-Predictiveness Audit (Interim)",
        "",
        "Spearman correlations use named target shifts as rows. Intervals "
        "resample detector runs as clusters and are descriptive because the "
        "current run matrix is incomplete. Detector degradation and ungated "
        "calibration error are separate outcomes; neither is inferred from "
        "the other.",
        "",
        "| Scope | Predictor | Outcome | Shift rows | Run clusters | rho [95% cluster bootstrap CI] |",
        "|---|---|---|---:|---:|---:|",
    ]
    for scope in payload["scopes"]:
        for item in scope["correlations"]:
            lines.append(
                f"| {scope['scope']} | {item['predictor']} | {item['outcome']} | "
                f"{item['n_shift_rows']} | {item['n_run_clusters']} | {format_ci(item)} |"
            )
    lines.extend(
        [
            "",
            "Correlations do not establish causality. A diagnostic claim is "
            "supported only when the direction is stable across detectors and "
            "the final cluster-bootstrap interval is informative.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    if args.bootstrap_replicates <= 0:
        raise SystemExit("--bootstrap-replicates must be positive.")
    paths = find_results(args.root)
    rows = extract_rows(paths)
    if not rows:
        raise RuntimeError("No complete primary mixed-pool result rows found.")

    scopes = []
    seed_sequence = np.random.SeedSequence(args.seed)
    scope_specs = [("all", rows)] + [
        (detector, [row for row in rows if row["detector"] == detector])
        for detector in sorted({row["detector"] for row in rows})
    ]
    detector_categories = sorted(
        {(row["detector"], row["category"]) for row in rows}
    )
    for detector, category in detector_categories:
        selected = [
            row
            for row in rows
            if row["detector"] == detector and row["category"] == category
        ]
        if len({row["run_id"] for row in selected}) >= 2 and len(selected) >= 6:
            scope_specs.append((f"{detector}/{category}", selected))
    child_sequences = seed_sequence.spawn(
        len(scope_specs) * len(PREDICTORS) * len(OUTCOMES)
    )
    sequence_index = 0
    for scope_name, scope_rows in scope_specs:
        correlations = []
        for predictor in PREDICTORS:
            for outcome in OUTCOMES:
                correlations.append(
                    bootstrap_correlation(
                        scope_rows,
                        predictor,
                        outcome,
                        args.bootstrap_replicates,
                        np.random.default_rng(child_sequences[sequence_index]),
                    )
                )
                sequence_index += 1
        scopes.append(
            {
                "scope": scope_name,
                "n_shift_rows": len(scope_rows),
                "n_run_clusters": len({row["run_id"] for row in scope_rows}),
                "correlations": correlations,
                "gate_outcome_groups": group_summary(scope_rows),
            }
        )

    payload = {
        "artifact_type": "support_diagnostic_failure_predictiveness",
        "status": "complete",
        "bootstrap": {
            "replicates": args.bootstrap_replicates,
            "seed": args.seed,
            "unit": "detector run cluster",
            "interval": "95% percentile",
        },
        "result_file_count": len(paths),
        "target_shift_row_count": len(rows),
        "rows": rows,
        "scopes": scopes,
    }
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output_json.with_suffix(args.output_json.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    temporary.replace(args.output_json)
    args.output_markdown.write_text(markdown(payload), encoding="utf-8")
    print(
        json.dumps(
            {
                "result_file_count": len(paths),
                "target_shift_row_count": len(rows),
                "scope_count": len(scopes),
                "output_json": str(args.output_json),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
