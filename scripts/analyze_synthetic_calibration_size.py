#!/usr/bin/env python3
"""Controlled synthetic test of the calibration-size requirement.

Equation (7) of the manuscript states that a query-weighted split-conformal
threshold is finite only when n >= n_min(x*) = ceil((1-alpha)/alpha *
w*/mean(w_cal)). In the benchmark runs the true density ratio is unknown, so
the requirement could only be computed, not tested. This script builds source
and target distributions whose density ratio is known in closed form, varies
the calibration size n and the overlap of the two feature distributions, and
measures what the gates of the protocol actually do.

Data-generating process (all images "normal"; covariate shift holds exactly,
because the score depends on the embedding through the same conditional law in
both domains):

* embedding h in R^8; source h ~ N(0, I);
* mean-shift scenarios: target h ~ N(delta e1, I), delta in DELTAS, true ratio
  w(h) = exp(delta h1 - delta^2/2), Bayes domain AUROC Phi(delta/sqrt 2);
* a partial-support scenario: target is 0.7 N(0.5 e1, I) + 0.3 N(6 e2, I), i.e.
  a well-overlapping majority and a 30% mode far outside the source;
* normal score s = (h1 + h2)/2 + sqrt(1/2) eps, eps ~ N(0, 1), so the target
  normal scores move with the shift, as shifted normal images do in practice.

Per scenario and replicate the script draws 150 source training images, a
nested pool of up to 20,000 source calibration images (the first n are used),
200 unlabeled target-reference images, and 2,000 separate target queries.
Three weightings are compared:

* ``oracle``: the true ratio, unclipped (the textbook weighted conformal case);
* ``oracle-clipped``: the true ratio clipped to [0.05, 20] and divided by the
  mean source weight, as in the protocol;
* ``estimated``: the protocol itself, ``crossfit_density_ratio`` (five-fold
  logistic domain classifier, PCA, clipping, normalisation) fitted on the
  source images (training + calibration) against the reference pool.

For every n the script records the share of queries with a finite weighted
threshold, the share predicted by equation (7) from the 36-image pilot that the
benchmark runs had (``pilot``) and, for the oracle weightings, from the
population weight distribution (``population``); the Kish ESS ratio and the
ESS gate (0.30); the kNN support gate (k = 5, source 0.95 quantile, fitted on
the same source images); the strict-route coverage; and the false-alarm rate of
the automatic decisions on target-normal queries (nominal alpha = 0.05).

Seeds are fixed (``MASTER_SEED``); results do not depend on the worker count.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import math
import os
from pathlib import Path
import platform
import sys
import time
from typing import Any

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from shiftsafe_iad.calibration.conformal import (  # noqa: E402
    effective_sample_size,
    weighted_conformal_threshold,
)
from shiftsafe_iad.calibration.density_ratio import (  # noqa: E402
    crossfit_density_ratio,
    local_source_support,
)

MASTER_SEED = 20261022
ALPHA = 0.05
CLIP = (0.05, 20.0)
MIN_ESS = 0.30
DIM = 8
N_TRAIN = 150
N_REF = 200
N_QUERY = 2000
PILOT_N = 36
N_GRID = (20, 36, 72, 150, 300, 600, 1200, 2500, 5000, 7600, 10000, 20000)
DELTAS = (0.25, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0)
PARTIAL = {"name": "partial", "inlier_delta": 0.5, "novel_fraction": 0.3, "novel_offset": 6.0}
MODES = ("oracle", "oracle-clipped", "estimated")
POPULATION_DRAWS = 400_000


def scenarios() -> list[dict[str, Any]]:
    rows = [{"name": f"delta={d:g}", "kind": "shift", "delta": d} for d in DELTAS]
    rows.append({"kind": "partial", **PARTIAL})
    return rows


def normal_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def sample_source(rng: np.random.Generator, count: int) -> np.ndarray:
    return rng.standard_normal((count, DIM))


def sample_target(rng: np.random.Generator, scenario: dict[str, Any], count: int) -> np.ndarray:
    h = rng.standard_normal((count, DIM))
    if scenario["kind"] == "shift":
        h[:, 0] += scenario["delta"]
        return h
    novel = rng.random(count) < scenario["novel_fraction"]
    h[~novel, 0] += scenario["inlier_delta"]
    h[novel, 1] += scenario["novel_offset"]
    return h


def true_ratio(h: np.ndarray, scenario: dict[str, Any]) -> np.ndarray:
    """p_target(h) / p_source(h) in closed form (computed in log space)."""
    if scenario["kind"] == "shift":
        d = scenario["delta"]
        return np.exp(np.minimum(d * h[:, 0] - 0.5 * d * d, 700.0))
    d, m, pi = scenario["inlier_delta"], scenario["novel_offset"], scenario["novel_fraction"]
    inlier = (1 - pi) * np.exp(d * h[:, 0] - 0.5 * d * d)
    novel = pi * np.exp(np.minimum(m * h[:, 1] - 0.5 * m * m, 700.0))
    return inlier + novel


def scores_of(rng: np.random.Generator, h: np.ndarray) -> np.ndarray:
    return 0.5 * (h[:, 0] + h[:, 1]) + math.sqrt(0.5) * rng.standard_normal(len(h))


def population_summary(scenario: dict[str, Any], index: int) -> dict[str, Any]:
    """Population quantities from a large independent draw."""
    rng = np.random.default_rng(np.random.SeedSequence([MASTER_SEED, 999, index]))
    hs = sample_source(rng, POPULATION_DRAWS)
    ht = sample_target(rng, scenario, POPULATION_DRAWS)
    ws, wt = true_ratio(hs, scenario), true_ratio(ht, scenario)
    # Bayes domain AUROC: rank statistic of the true log ratio.
    ls, lt = np.log(ws), np.log(wt)
    order = np.argsort(np.concatenate((ls, lt)), kind="stable")
    ranks = np.empty(len(order))
    ranks[order] = np.arange(1, len(order) + 1)
    auc = (ranks[len(ls):].sum() - len(lt) * (len(lt) + 1) / 2) / (len(ls) * len(lt))
    clipped_source_mean = float(np.clip(ws, *CLIP).mean())
    wt_clip = np.clip(wt, *CLIP) / clipped_source_mean
    ws_clip = np.clip(ws, *CLIP) / clipped_source_mean
    out = {
        "bayes_domain_auc": float(auc),
        # Population ESS ratio 1/E_s[w^2] (E_s[w] = 1 for the true ratio);
        # E_s[w^2] = E_t[w], estimated from target draws to avoid the heavy tail.
        "population_ess_ratio_oracle": float(1.0 / wt.mean()),
        "population_ess_ratio_clipped": float(ws_clip.mean() ** 2 / np.square(ws_clip).mean()),
        "population_finite_share": {},
    }
    if scenario["kind"] == "shift":
        d = scenario["delta"]
        out["analytic_bayes_domain_auc"] = normal_cdf(d / math.sqrt(2.0))
        out["analytic_ess_ratio_oracle"] = math.exp(-d * d)
    for mode, weights in (("oracle", wt), ("oracle-clipped", wt_clip)):
        out["population_finite_share"][mode] = {
            str(n): float(np.mean(weights <= ALPHA * n / (1 - ALPHA))) for n in N_GRID
        }
    return out


def finite_thresholds(
    cal_scores: np.ndarray, cal_weights: np.ndarray, query_weights: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Vectorised query-weighted threshold (same rule as weighted_conformal_threshold)."""
    order = np.argsort(cal_scores, kind="stable")
    sorted_scores = cal_scores[order]
    cumulative = np.cumsum(cal_weights[order])
    mass = float(cumulative[-1])
    required = (1 - ALPHA) * (mass + query_weights)
    tolerance = np.finfo(np.float64).eps * max(1.0, mass) * 16
    finite = required <= mass + tolerance
    index = np.minimum(np.searchsorted(cumulative, required, side="left"), len(cal_scores) - 1)
    thresholds = np.where(finite, sorted_scores[index], np.inf)
    return thresholds, finite


def n_min(cal_weights: np.ndarray, query_weights: np.ndarray) -> np.ndarray:
    ratio = query_weights / float(cal_weights.mean())
    return np.ceil((1 - ALPHA) / ALPHA * ratio - 1e-9)


def mode_weights(
    mode: str,
    scenario: dict[str, Any],
    source_h: np.ndarray,
    ref_h: np.ndarray,
    query_h: np.ndarray,
    n: int,
) -> tuple[np.ndarray, np.ndarray, float | None]:
    """Return (calibration weights, query weights, domain AUROC) for the first n calibration images."""
    if mode == "oracle":
        return true_ratio(source_h[N_TRAIN:], scenario), true_ratio(query_h, scenario), None
    if mode == "oracle-clipped":
        ws = np.clip(true_ratio(source_h, scenario), *CLIP)
        wq = np.clip(true_ratio(query_h, scenario), *CLIP)
        stabilisation = float(ws.mean())
        return ws[N_TRAIN:] / stabilisation, wq / stabilisation, None
    target = np.concatenate((ref_h, query_h), axis=0)
    mask = np.zeros(len(target), dtype=bool)
    mask[: len(ref_h)] = True
    result = crossfit_density_ratio(source_h, target, target_reference_mask=mask, weight_clip=CLIP)
    return result.source_weights[N_TRAIN:], result.target_weights[len(ref_h):], result.domain_auc


def run_replicate(task: tuple[int, int]) -> dict[str, Any]:
    scenario_index, rep = task
    scenario = scenarios()[scenario_index]
    rng = np.random.default_rng(np.random.SeedSequence([MASTER_SEED, scenario_index, rep]))
    train_h = sample_source(rng, N_TRAIN)
    cal_h = sample_source(rng, max(N_GRID))
    cal_s = scores_of(rng, cal_h)
    ref_h = sample_target(rng, scenario, N_REF)
    query_h = sample_target(rng, scenario, N_QUERY)
    query_s = scores_of(rng, query_h)

    rows: list[dict[str, Any]] = []
    pilot_nmin: dict[str, np.ndarray] = {}
    for n in sorted(N_GRID, key=lambda value: (value != PILOT_N, value)):
        source_h = np.concatenate((train_h, cal_h[:n]), axis=0)
        support = local_source_support(source_h, query_h).supported
        scores = cal_s[:n]
        ordinary, _ = finite_thresholds(scores, np.ones(n), np.ones(N_QUERY))
        ordinary_far = float(np.mean(query_s > ordinary))
        for mode in MODES:
            cal_w, query_w, auc = mode_weights(mode, scenario, source_h, ref_h, query_h, n)
            cal_w = np.maximum(cal_w, np.finfo(np.float64).tiny)
            query_w = np.clip(query_w, np.finfo(np.float64).tiny, np.finfo(np.float64).max / 4)
            thresholds, finite = finite_thresholds(scores, cal_w, query_w)
            requirement = n_min(cal_w, query_w)
            mismatch = int(np.sum((requirement <= n) != finite))
            # Spot-check the vectorised rule against the package implementation.
            for j in range(0, N_QUERY, 400):
                reference = weighted_conformal_threshold(scores, cal_w, float(query_w[j]), ALPHA)
                if not (reference == thresholds[j] or (math.isinf(reference) and math.isinf(thresholds[j]))):
                    raise AssertionError(f"threshold mismatch {scenario['name']} n={n} {mode}")
            if n == PILOT_N:
                pilot_nmin[mode] = requirement
            ess_ratio = effective_sample_size(cal_w) / n
            ess_pass = ess_ratio >= MIN_ESS
            flagged = query_s > thresholds
            strict = finite & support & ess_pass
            resolution_ess = finite & ess_pass

            def rate(mask: np.ndarray) -> float | None:
                return float(np.mean(flagged[mask])) if mask.any() else None

            rows.append(
                {
                    "scenario": scenario["name"],
                    "rep": rep,
                    "n": n,
                    "mode": mode,
                    "domain_auc": auc,
                    "finite_share": float(finite.mean()),
                    "pilot_predicted_finite_share": float(np.mean(pilot_nmin[mode] <= n)),
                    "median_n_min": float(np.median(requirement)),
                    "formula_mismatches": mismatch,
                    "ess_ratio": float(ess_ratio),
                    "ess_pass": bool(ess_pass),
                    "support_share": float(support.mean()),
                    "strict_share": float(strict.mean()),
                    "resolution_ess_share": float(resolution_ess.mean()),
                    "far_marginal": float(np.mean(flagged)),
                    "far_finite": rate(finite),
                    "far_strict": rate(strict),
                    "ordinary_far": ordinary_far,
                }
            )
    return {"scenario_index": scenario_index, "rep": rep, "rows": rows}


def summarise(values: list[float | None]) -> dict[str, Any]:
    kept = np.asarray([v for v in values if v is not None], dtype=np.float64)
    if not len(kept):
        return {"mean": None, "low": None, "high": None, "defined": 0}
    return {
        "mean": float(kept.mean()),
        "median": float(np.median(kept)),
        "low": float(np.quantile(kept, 0.025)),
        "high": float(np.quantile(kept, 0.975)),
        "defined": int(len(kept)),
    }


METRICS = (
    "domain_auc",
    "finite_share",
    "pilot_predicted_finite_share",
    "median_n_min",
    "ess_ratio",
    "ess_pass",
    "support_share",
    "strict_share",
    "resolution_ess_share",
    "far_marginal",
    "far_finite",
    "far_strict",
    "ordinary_far",
)


def aggregate(rows: list[dict[str, Any]], populations: dict[str, Any]) -> list[dict[str, Any]]:
    cells: dict[tuple[str, int, str], list[dict[str, Any]]] = {}
    for row in rows:
        cells.setdefault((row["scenario"], row["n"], row["mode"]), []).append(row)
    names = [s["name"] for s in scenarios()]
    out = []
    for (name, n, mode), items in sorted(
        cells.items(), key=lambda kv: (names.index(kv[0][0]), MODES.index(kv[0][2]), kv[0][1])
    ):
        record: dict[str, Any] = {"scenario": name, "n": n, "mode": mode, "reps": len(items)}
        for metric in METRICS:
            values = [None if item[metric] is None else float(item[metric]) for item in items]
            record[metric] = summarise(values)
        record["formula_mismatches"] = int(sum(item["formula_mismatches"] for item in items))
        population = populations[name]["population_finite_share"].get(mode)
        record["population_predicted_finite_share"] = None if population is None else population[str(n)]
        record["pilot_signed_error"] = (
            record["pilot_predicted_finite_share"]["mean"] - record["finite_share"]["mean"]
        )
        record["pilot_abs_error"] = abs(record["pilot_signed_error"])
        out.append(record)
    return out


def headline(cells: list[dict[str, Any]], populations: dict[str, Any]) -> list[dict[str, Any]]:
    """One line per scenario and weighting for the manuscript text."""
    lookup = {(c["scenario"], c["mode"], c["n"]): c for c in cells}
    rows = []
    for scenario in scenarios():
        name = scenario["name"]
        for mode in MODES:
            series = [lookup[(name, mode, n)] for n in N_GRID]
            pilot_err = [c["pilot_abs_error"] for c in series]
            first_half = next((c["n"] for c in series if c["finite_share"]["mean"] >= 0.5), None)
            pilot_half = next(
                (c["n"] for c in series if c["pilot_predicted_finite_share"]["mean"] >= 0.5), None
            )
            rows.append(
                {
                    "scenario": name,
                    "mode": mode,
                    "bayes_domain_auc": populations[name]["bayes_domain_auc"],
                    "estimated_domain_auc_n36": lookup[(name, "estimated", PILOT_N)]["domain_auc"]["mean"],
                    "pilot_median_n_min": lookup[(name, mode, PILOT_N)]["median_n_min"]["median"],
                    "max_pilot_abs_error": max(pilot_err),
                    "min_pilot_signed_error": min(c["pilot_signed_error"] for c in series),
                    "max_pilot_signed_error": max(c["pilot_signed_error"] for c in series),
                    "median_n_min_nmax": series[-1]["median_n_min"]["median"],
                    "first_n_finite_half": first_half,
                    "pilot_first_n_finite_half": pilot_half,
                    "finite_share_n36": lookup[(name, mode, PILOT_N)]["finite_share"]["mean"],
                    "finite_share_nmax": series[-1]["finite_share"]["mean"],
                    "strict_share_n36": lookup[(name, mode, PILOT_N)]["strict_share"]["mean"],
                    "strict_share_nmax": series[-1]["strict_share"]["mean"],
                    "max_strict_share": max(c["strict_share"]["mean"] for c in series),
                    "resolution_ess_share_nmax": series[-1]["resolution_ess_share"]["mean"],
                    "support_share_nmax": series[-1]["support_share"]["mean"],
                    "ess_ratio_n36": lookup[(name, mode, PILOT_N)]["ess_ratio"]["mean"],
                    "ess_ratio_nmax": series[-1]["ess_ratio"]["mean"],
                    "ess_pass_nmax": series[-1]["ess_pass"]["mean"],
                    "far_finite_nmax": series[-1]["far_finite"]["mean"],
                    "far_strict_nmax": series[-1]["far_strict"]["mean"],
                    "far_marginal_nmax": series[-1]["far_marginal"]["mean"],
                    "ordinary_far_nmax": series[-1]["ordinary_far"]["mean"],
                    "formula_mismatches": sum(c["formula_mismatches"] for c in series),
                }
            )
    return rows


def fmt(value: Any, digits: int = 3) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# Controlled synthetic test of the calibration-size requirement",
        "",
        f"Replicates per cell: {payload['config']['reps']}; alpha = {ALPHA}; clip = {CLIP}; "
        f"pilot n = {PILOT_N}; n grid = {', '.join(map(str, N_GRID))}.",
        "",
        "## Headline per scenario and weighting (means over replicates; nmax = 20,000)",
        "",
        "| Scenario | Weights | Bayes AUROC | est. AUROC | pilot median n_min | max pilot err | n@50% finite (obs / pilot) | finite n=36 | finite nmax | ESS n=36 | ESS nmax | ESS pass nmax | support nmax | strict n=36 | strict nmax | max strict | FAR finite nmax | FAR strict nmax | ordinary FAR | mismatches |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in payload["headline"]:
        lines.append(
            "| " + " | ".join(
                [
                    r["scenario"], r["mode"], fmt(r["bayes_domain_auc"]), fmt(r["estimated_domain_auc_n36"]),
                    fmt(r["pilot_median_n_min"], 0), fmt(r["max_pilot_abs_error"]),
                    f"{fmt(r['first_n_finite_half'])} / {fmt(r['pilot_first_n_finite_half'])}",
                    fmt(r["finite_share_n36"]), fmt(r["finite_share_nmax"]),
                    fmt(r["ess_ratio_n36"]), fmt(r["ess_ratio_nmax"]), fmt(r["ess_pass_nmax"]),
                    fmt(r["support_share_nmax"]), fmt(r["strict_share_n36"]), fmt(r["strict_share_nmax"]),
                    fmt(r["max_strict_share"]), fmt(r["far_finite_nmax"]), fmt(r["far_strict_nmax"]),
                    fmt(r["ordinary_far_nmax"]), str(r["formula_mismatches"]),
                ]
            ) + " |"
        )
    lines += ["", "## Population quantities", "", "| Scenario | Bayes AUROC | oracle ESS ratio | clipped ESS ratio |", "|---|---|---|---|"]
    for name, pop in payload["population"].items():
        lines.append(
            f"| {name} | {pop['bayes_domain_auc']:.4f} | {pop['population_ess_ratio_oracle']:.4g} | {pop['population_ess_ratio_clipped']:.4f} |"
        )
    lines += ["", "## Finite-threshold share by n (observed / pilot prediction / population prediction)", ""]
    for scenario in scenarios():
        for mode in MODES:
            cells = [c for c in payload["cells"] if c["scenario"] == scenario["name"] and c["mode"] == mode]
            parts = []
            for c in cells:
                pop = c["population_predicted_finite_share"]
                parts.append(
                    f"{c['n']}: {c['finite_share']['mean']:.3f}/{c['pilot_predicted_finite_share']['mean']:.3f}"
                    + ("" if pop is None else f"/{pop:.3f}")
                )
            lines.append(f"- {scenario['name']} {mode}: " + "; ".join(parts))
    lines.append("")
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reps", type=int, default=100)
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-markdown", type=Path, required=True)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    started = time.time()
    tasks = [(i, rep) for i in range(len(scenarios())) for rep in range(args.reps)]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(run_replicate, tasks, chunksize=1))
        populations_list = list(pool.map(population_summary, scenarios(), range(len(scenarios()))))
    populations = {s["name"]: p for s, p in zip(scenarios(), populations_list)}
    rows = [row for result in sorted(results, key=lambda r: (r["scenario_index"], r["rep"])) for row in result["rows"]]
    cells = aggregate(rows, populations)
    payload = {
        "config": {
            "master_seed": MASTER_SEED,
            "reps": args.reps,
            "alpha": ALPHA,
            "clip": CLIP,
            "min_ess_ratio": MIN_ESS,
            "dim": DIM,
            "n_train": N_TRAIN,
            "n_reference": N_REF,
            "n_query": N_QUERY,
            "pilot_n": PILOT_N,
            "n_grid": N_GRID,
            "deltas": DELTAS,
            "partial": PARTIAL,
            "modes": MODES,
            "python": platform.python_version(),
            "numpy": np.__version__,
        },
        "population": populations,
        "headline": headline(cells, populations),
        "cells": cells,
        "runtime_seconds": round(time.time() - started, 1),
    }
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    args.output_markdown.write_text(markdown(payload), encoding="utf-8")
    print(f"wrote {args.output_json} ({len(rows)} rows, {payload['runtime_seconds']} s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
