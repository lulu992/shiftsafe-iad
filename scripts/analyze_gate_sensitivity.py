#!/usr/bin/env python3
"""Gate-parameter sensitivity and risk-coverage frontier from stored evaluations.

Each run carries the primary mixed-pool evaluation (``shiftsafe/mixed``) and
one-factor-at-a-time variants written by ``s1_sens.sbatch``
(``shiftsafe/mixed-<tag>``: neighbours k, support quantile, PCA components,
weight-clip upper bound, alpha, and a small (quantile, alpha) grid). For every
configuration the global ESS gate is re-applied at each threshold of a grid,
exactly as in ``analyze_ess_threshold_sweep.py``:

* deterministic route: resolution OR support OR ESS
  (``weighted_conformal_matched_local_support`` on shifts that pass ESS);
* randomized route: support OR ESS
  (``randomized:weighted_matched_support_only`` on shifts that pass ESS).

At the configuration's own ESS threshold the rebuilt rows are checked against
the stored compound-gate rows. Outputs pooled target-shift operating points
(all configurations x ESS thresholds), their Pareto front in
(automatic coverage up, defect escape down), and the prospective
reference/query split next to the transductive primary pool.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import re
from typing import Any

from analyze_ess_threshold_sweep import (
    METRICS,
    ROUTES,
    category_name,
    counts,
    detector_name,
    route_row,
)


ESS_GRID = (0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50)
PRIMARY = {
    "alpha": 0.05,
    "min_ess_ratio": 0.30,
    "support_quantile": 0.95,
    "neighbors": 5,
    "pca_components": 32,
    "weight_clip": [0.05, 20.0],
}
# factor -> tags, in display order; the primary configuration is tag "primary".
FACTORS = {
    "neighbors k": ("k3", "primary", "k10", "k20"),
    "support quantile": ("q090", "primary", "q099"),
    "PCA components": ("pca8", "pca16", "primary", "pca64"),
    "weight-clip upper bound": ("clip5", "clip10", "primary", "clip50"),
    "alpha": ("a0010", "a0025", "primary", "a0100", "a0200"),
}
PARAMETER_KEYS = tuple(PRIMARY)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", action="append", type=Path, required=True)
    parser.add_argument("--label", required=True, help="Benchmark label for the report.")
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-markdown", type=Path, required=True)
    return parser.parse_args()


def run_dirs(roots: list[Path]) -> list[Path]:
    found = {
        path.parent.parent.parent
        for root in roots
        for path in root.glob("*/shiftsafe/mixed/result.json")
    }
    if not found:
        raise FileNotFoundError("No <run>/shiftsafe/mixed/result.json under the roots.")
    return sorted(found)


def load_complete(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("status") != "complete":
        raise ValueError(f"Incomplete evaluation: {path}")
    return payload


def configuration(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: payload[key] for key in PARAMETER_KEYS}


def tag_of(directory: str) -> str | None:
    if directory == "mixed":
        return "primary"
    match = re.fullmatch(r"mixed-(.+)", directory)
    return match.group(1) if match else None


def check_reconstruction(shift: dict[str, Any], threshold: float, path: Path) -> None:
    passes = float(shift["density_ratio"]["calibration_ess_ratio"]) >= threshold
    if bool(shift["support"]["global_ess_failure"]) == passes:
        raise ValueError(f"Stored ESS flag disagrees with stored ratio in {path}")
    stored_randomized = shift["randomized_conformal_monte_carlo"][
        "weighted_matched_ess_support"
    ]
    stored = {
        "deterministic": {
            metric: float(shift["weighted_conformal_ess_support_gate"][metric])
            for metric in METRICS
        },
        "randomized": {
            "automatic_coverage": float(stored_randomized["automatic_coverage"]),
            "false_alarm_rate_total_normal": float(
                stored_randomized["false_alarm_rate_total_normal"]["mean"]
            ),
            "miss_rate_total_anomalous": float(
                stored_randomized["miss_rate_total_anomalous"]["mean"]
            ),
        },
    }
    for route in ROUTES:
        rebuilt = route_row(shift, route, passes)
        for metric in METRICS:
            if not math.isclose(rebuilt[metric], stored[route][metric], abs_tol=1e-12):
                raise ValueError(
                    f"Reconstruction mismatch ({route}, {metric}, shift "
                    f"{shift['shift']}) in {path}"
                )


def empty_total() -> dict[str, float]:
    return defaultdict(float)


def pooled_row(total: dict[str, float]) -> dict[str, Any]:
    return {
        "target_images": int(total["num_images"]),
        "automatic_decisions": total["automatic_count"],
        "automatic_coverage": total["automatic_count"] / total["num_images"],
        "false_alarm_rate_total_normal": total["false_alarm_count"]
        / total["normal_images"],
        "miss_rate_total_anomalous": total["miss_count"] / total["anomalous_images"],
        "shifts_passing_ess": int(total["shifts_passing_ess"]),
        "target_shift_runs": int(total["shifts"]),
    }


def add(total: dict[str, float], shift: dict[str, Any], row: dict[str, float], passes: bool) -> None:
    num_images, normal_images, anomalous_images = counts(shift)
    total["num_images"] += num_images
    total["normal_images"] += normal_images
    total["anomalous_images"] += anomalous_images
    total["automatic_count"] += row["automatic_count"]
    total["false_alarm_count"] += row["false_alarm_count"]
    total["miss_count"] += row["miss_count"]
    total["shifts"] += 1
    total["shifts_passing_ess"] += int(passes)


def pareto(points: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Points not dominated in (coverage higher, escape lower)."""
    front = []
    for point in points:
        dominated = any(
            other["automatic_coverage"] >= point["automatic_coverage"]
            and other["miss_rate_total_anomalous"] <= point["miss_rate_total_anomalous"]
            and (
                other["automatic_coverage"] > point["automatic_coverage"]
                or other["miss_rate_total_anomalous"] < point["miss_rate_total_anomalous"]
            )
            for other in points
        )
        if not dominated:
            front.append(point)
    return sorted(front, key=lambda item: item["automatic_coverage"])


def main() -> int:
    args = parse_args()
    runs = run_dirs(args.root)
    # (scope, tag, route, ess threshold) -> pooled totals; scope = "all" or detector
    totals: dict[tuple[str, str, str, float], dict[str, float]] = defaultdict(empty_total)
    configs: dict[str, dict[str, Any]] = {}
    tag_runs: dict[str, set[str]] = defaultdict(set)
    prospective: dict[tuple[str, str, str], dict[str, float]] = defaultdict(empty_total)
    run_ids = []

    for run in runs:
        primary_path = run / "shiftsafe" / "mixed" / "result.json"
        primary = load_complete(primary_path)
        if configuration(primary) != PRIMARY or primary.get("analysis_tag"):
            raise ValueError(f"Primary contract mismatch in {primary_path}")
        run_id = str(primary["run_id"])
        run_ids.append(run_id)
        detector = detector_name(run_id)
        category_name(run_id)
        for directory in sorted(path.name for path in (run / "shiftsafe").iterdir()):
            tag = tag_of(directory)
            if tag is None:
                continue
            path = run / "shiftsafe" / directory / "result.json"
            payload = load_complete(path)
            if payload["target_pool_mode"] != "mixed" or payload["run_id"] != run_id:
                raise ValueError(f"Unexpected evaluation in {path}")
            config = configuration(payload)
            if tag in configs and configs[tag] != config:
                raise ValueError(f"Configuration of tag {tag!r} differs across runs: {path}")
            configs[tag] = config
            tag_runs[tag].add(run_id)
            own_threshold = float(payload["min_ess_ratio"])
            for shift in payload["shifts"]:
                if int(shift["shift"]) == 0:
                    continue
                check_reconstruction(shift, own_threshold, path)
                ratio = float(shift["density_ratio"]["calibration_ess_ratio"])
                for threshold in sorted(set(ESS_GRID) | {own_threshold}):
                    passes = ratio >= threshold
                    for route in ROUTES:
                        row = route_row(shift, route, passes)
                        for scope in ("all", detector):
                            add(totals[(scope, tag, route, threshold)], shift, row, passes)

        # Prospective split: disjoint reference / query halves.
        for directory, pool in (("mixed", "transductive"), ("prospective-f50", "prospective")):
            path = run / "shiftsafe" / directory / "result.json"
            if not path.exists():
                raise FileNotFoundError(f"Missing {path}")
            payload = load_complete(path)
            for shift in payload["shifts"]:
                if int(shift["shift"]) == 0:
                    continue
                passes = not bool(shift["support"]["global_ess_failure"])
                for route in ROUTES:
                    row = route_row(shift, route, passes)
                    for scope in ("all", detector):
                        add(prospective[(scope, pool, route)], shift, row, passes)

    expected = set(run_ids)
    incomplete = {tag: sorted(expected - got) for tag, got in tag_runs.items() if got != expected}
    if incomplete:
        raise ValueError(f"Configurations missing on some runs: {incomplete}")

    def label_for(tag: str) -> str:
        config = configs[tag]
        changed = [
            f"{key}={config[key]}"
            for key in PARAMETER_KEYS
            if config[key] != PRIMARY[key]
        ]
        return ", ".join(changed) if changed else "primary"

    scopes = ["all"] + sorted({detector_name(run_id) for run_id in run_ids})
    points = []
    for (scope, tag, route, threshold), total in sorted(totals.items()):
        points.append(
            {
                "scope": scope,
                "tag": tag,
                "configuration": label_for(tag),
                "route": route,
                "ess_threshold": threshold,
                **pooled_row(total),
            }
        )

    def point(scope: str, tag: str, route: str, threshold: float) -> dict[str, Any]:
        return next(
            item
            for item in points
            if item["scope"] == scope
            and item["tag"] == tag
            and item["route"] == route
            and item["ess_threshold"] == threshold
        )

    one_factor = []
    for factor, tags in FACTORS.items():
        for tag in tags:
            if tag not in configs:
                raise ValueError(f"Configuration {tag!r} not found under the roots")
            for scope in scopes:
                for route in ROUTES:
                    one_factor.append(
                        {
                            "factor": factor,
                            **point(scope, tag, route, configs[tag]["min_ess_ratio"]),
                        }
                    )

    fronts = {
        f"{scope}|{route}": pareto(
            [item for item in points if item["scope"] == scope and item["route"] == route]
        )
        for scope in scopes
        for route in ROUTES
    }
    prospective_rows = [
        {"scope": scope, "pool": pool, "route": route, **pooled_row(total)}
        for (scope, pool, route), total in sorted(prospective.items())
    ]

    payload = {
        "artifact_type": "gate_sensitivity_frontier",
        "label": args.label,
        "run_count": len(run_ids),
        "runs": sorted(run_ids),
        "primary_configuration": PRIMARY,
        "configurations": {tag: configs[tag] for tag in sorted(configs)},
        "ess_grid": list(ESS_GRID),
        "reconstruction_check": "passed at each configuration's own ESS threshold",
        "one_factor": one_factor,
        "operating_points": points,
        "pareto_fronts": fronts,
        "prospective_split": prospective_rows,
    }
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    args.output_markdown.write_text(markdown(payload, scopes), encoding="utf-8")
    print(f"Wrote {args.output_json} and {args.output_markdown}")
    return 0


def pct(value: float) -> str:
    return f"{100.0 * value:.2f}"


def markdown(payload: dict[str, Any], scopes: list[str]) -> str:
    lines = [
        f"# Gate Sensitivity and Risk-Coverage Frontier ({payload['label']})",
        "",
        f"{payload['run_count']} runs, target shifts only, pooled over runs. Each "
        "row changes one parameter from the primary configuration (alpha 0.05, "
        "ESS 0.30, support quantile 0.95, k 5, 32 PCA components, weight clip "
        "[0.05, 20]). Rates are percentages of all target images (coverage), all "
        "normal images (FAR) and all anomalous images (escape).",
    ]
    for scope in scopes:
        for route in ROUTES:
            lines.extend(
                [
                    "",
                    f"## One factor at a time: {scope}, {route} route",
                    "",
                    "| Factor | Configuration | Automatic decisions | Coverage | FAR | Escape |",
                    "|---|---|---:|---:|---:|---:|",
                ]
            )
            for item in payload["one_factor"]:
                if item["scope"] != scope or item["route"] != route:
                    continue
                lines.append(
                    f"| {item['factor']} | {item['configuration']} | "
                    f"{item['automatic_decisions']:.1f} / {item['target_images']} | "
                    f"{pct(item['automatic_coverage'])} | "
                    f"{pct(item['false_alarm_rate_total_normal'])} | "
                    f"{pct(item['miss_rate_total_anomalous'])} |"
                )
    for key, front in payload["pareto_fronts"].items():
        scope, route = key.split("|")
        lines.extend(
            [
                "",
                f"## Pareto front (coverage up, escape down): {scope}, {route} route",
                "",
                "| Configuration | ESS threshold | Coverage | FAR | Escape |",
                "|---|---:|---:|---:|---:|",
            ]
        )
        for item in front:
            lines.append(
                f"| {item['configuration']} | {item['ess_threshold']:.2f} | "
                f"{pct(item['automatic_coverage'])} | "
                f"{pct(item['false_alarm_rate_total_normal'])} | "
                f"{pct(item['miss_rate_total_anomalous'])} |"
            )
    lines.extend(
        [
            "",
            "## Prospective reference/query split",
            "",
            "The prospective pool fits the density ratio on a random half of each "
            "target batch and audits only the disjoint other half.",
            "",
            "| Scope | Pool | Route | Target images | Coverage | FAR | Escape |",
            "|---|---|---|---:|---:|---:|---:|",
        ]
    )
    for item in payload["prospective_split"]:
        lines.append(
            f"| {item['scope']} | {item['pool']} | {item['route']} | "
            f"{item['target_images']} | {pct(item['automatic_coverage'])} | "
            f"{pct(item['false_alarm_rate_total_normal'])} | "
            f"{pct(item['miss_rate_total_anomalous'])} |"
        )
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
