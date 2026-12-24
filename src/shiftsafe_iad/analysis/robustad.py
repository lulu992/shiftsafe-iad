"""RobustAD result aggregation using the benchmark's published ARD metric."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from statistics import fmean
from typing import Any


def _metric_value(row: Mapping[str, Any], metric: str) -> float:
    payload = row.get("metrics")
    if isinstance(payload, list) and len(payload) == 1:
        payload = payload[0]
    if not isinstance(payload, Mapping) or metric not in payload:
        raise KeyError(f"Metric {metric!r} is missing for shift {row.get('shift')!r}.")
    return float(payload[metric])


def aggregate_metric(
    rows: Iterable[Mapping[str, Any]],
    metric: str,
    *,
    source_shift: int = 0,
) -> dict[str, Any]:
    """Aggregate one metric over a source domain and its shifted targets.

    RobustAD defines ARD as mean(min(0, target_i - source)). It is therefore
    non-positive, and improvements in a target domain cannot offset failures in
    another. ``relative_ard_percent`` applies the same clipping after dividing
    by the source score; it is an additional diagnostic, not the paper metric.
    """

    values = {int(row["shift"]): _metric_value(row, metric) for row in rows}
    if source_shift not in values:
        raise ValueError(f"Source shift {source_shift} is absent.")
    target_values = {
        shift: value for shift, value in sorted(values.items()) if shift != source_shift
    }
    if not target_values:
        raise ValueError("At least one target shift is required.")

    source = values[source_shift]
    if source == 0:
        relative_ard_percent: float | None = None
    else:
        relative_ard_percent = 100.0 * fmean(
            min(0.0, (target - source) / source)
            for target in target_values.values()
        )
    worst_shift, worst_value = min(target_values.items(), key=lambda item: item[1])
    return {
        "metric": metric,
        "source_shift": source_shift,
        "source": source,
        "targets": {str(shift): value for shift, value in target_values.items()},
        "target_mean": fmean(target_values.values()),
        "target_std_population": (
            fmean(
                (value - fmean(target_values.values())) ** 2
                for value in target_values.values()
            )
            ** 0.5
        ),
        "worst_target_shift": worst_shift,
        "worst_target": worst_value,
        "ard": fmean(min(0.0, target - source) for target in target_values.values()),
        "relative_ard_percent": relative_ard_percent,
    }


def summarize_result(
    result: Mapping[str, Any],
    metrics: Iterable[str] = ("image_AUROC", "pixel_AUROC", "pixel_AUPRO"),
) -> dict[str, Any]:
    """Summarize every available metric in a completed baseline artifact."""

    if result.get("status") != "complete":
        raise ValueError(f"Run {result.get('run_id')!r} is not complete.")
    rows = result.get("results")
    if not isinstance(rows, list) or not rows:
        raise ValueError("Completed result has no per-shift rows.")

    summaries: dict[str, Any] = {}
    for metric in metrics:
        try:
            summaries[metric] = aggregate_metric(rows, metric)
        except KeyError:
            continue
    if not summaries:
        raise ValueError("None of the requested metrics are present.")
    return {
        "run_id": result.get("run_id"),
        "artifact_type": result.get("artifact_type"),
        "category": result.get("category"),
        "seed": result.get("seed"),
        "metrics": summaries,
    }
