#!/usr/bin/env python3
"""Summarise the efficiency endpoints recorded by every detector run.

Each detector run writes its GPU model, wall-clock time, training time, the
time spent fitting the anomaly-map normalisation quantiles, and the peak
allocated GPU memory into its top-level result.json.  Evaluation time is the
remainder of the wall-clock time (testing every domain and exporting scores
and embeddings).  Runs that overlapped in time on the same host shared one GPU,
which inflates their wall-clock time; the number of concurrent runs is
reported so the times are read as upper bounds for a dedicated GPU.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime
import json
from pathlib import Path
from statistics import mean, median
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--result", action="append", type=Path, required=True,
                        help="glob root; every */result.json below it with training_seconds is used")
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-markdown", type=Path, required=True)
    return parser.parse_args()


def detector(run_id: str) -> str:
    return "PatchCore" if "patchcore" in run_id.lower() else "EfficientAD-S"


def benchmark(run_id: str) -> str:
    return "AeBAD-S" if "aebad" in run_id.lower() else "RobustAD"


def stamp(value: str) -> datetime:
    return datetime.fromisoformat(value)


def main() -> int:
    args = parse_args()
    runs: list[dict[str, Any]] = []
    seen: set[str] = set()
    for root in args.result:
        for path in sorted(root.rglob("result.json")):
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if "training_seconds" not in payload or payload.get("status") not in (None, "complete"):
                continue
            run_id = payload.get("run_id") or path.parent.name
            if run_id in seen:
                continue
            seen.add(run_id)
            elapsed = float(payload["elapsed_seconds"])
            training = float(payload["training_seconds"])
            quantile = float(payload.get("quantile_seconds") or 0.0)
            runs.append({
                "run_id": run_id,
                "detector": detector(run_id),
                "benchmark": benchmark(run_id),
                "gpu": payload.get("gpu"),
                "host": payload.get("worker_hostname"),
                "started_at": payload.get("started_at"),
                "completed_at": payload.get("completed_at"),
                "elapsed_seconds": elapsed,
                "training_seconds": training,
                "quantile_seconds": quantile,
                "evaluation_seconds": max(elapsed - training - quantile, 0.0),
                "peak_memory_mib": float(payload["peak_memory_mib"]),
                "max_steps": payload.get("max_steps"),
            })

    for run in runs:
        if not (run["started_at"] and run["completed_at"]):
            run["max_concurrent_on_host"] = None
            continue
        start, end = stamp(run["started_at"]), stamp(run["completed_at"])
        overlapping = [
            other for other in runs
            if other["host"] == run["host"] and other["started_at"] and other["completed_at"]
            and stamp(other["started_at"]) < end and stamp(other["completed_at"]) > start
        ]
        run["max_concurrent_on_host"] = len(overlapping)

    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for run in runs:
        groups[(run["benchmark"], run["detector"])].append(run)

    def stats(values: list[float]) -> dict[str, float]:
        return {"mean": mean(values), "median": median(values), "min": min(values), "max": max(values)}

    summary = []
    for (bench, det), group in sorted(groups.items()):
        summary.append({
            "benchmark": bench,
            "detector": det,
            "runs": len(group),
            "gpus": sorted({r["gpu"] for r in group if r["gpu"]}),
            "max_steps": sorted({r["max_steps"] for r in group if r["max_steps"] is not None}),
            "training_minutes": stats([r["training_seconds"] / 60 for r in group]),
            "evaluation_minutes": stats([r["evaluation_seconds"] / 60 for r in group]),
            "elapsed_minutes": stats([r["elapsed_seconds"] / 60 for r in group]),
            "peak_memory_gib": stats([r["peak_memory_mib"] / 1024 for r in group]),
            "gpu_hours_total": sum(r["elapsed_seconds"] for r in group) / 3600,
            "runs_sharing_gpu": sum(1 for r in group if (r["max_concurrent_on_host"] or 1) > 1),
            "max_concurrent_on_host": max((r["max_concurrent_on_host"] or 1) for r in group),
        })
    out = {"artifact_type": "efficiency_endpoints", "runs": runs, "summary": summary}
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# Efficiency endpoints per detector run",
        "",
        "| Benchmark | Detector | Runs | GPU | Training min (median, range) | Evaluation min (median) "
        "| Wall-clock min (median) | Peak GPU memory GiB (max) | GPU-hours total | Runs sharing a GPU |",
        "|---|---|---:|---|---|---:|---:|---:|---:|---:|",
    ]
    for s in summary:
        t = s["training_minutes"]
        lines.append(
            f"| {s['benchmark']} | {s['detector']} | {s['runs']} | {', '.join(s['gpus'])} | "
            f"{t['median']:.1f} ({t['min']:.1f}–{t['max']:.1f}) | {s['evaluation_minutes']['median']:.1f} | "
            f"{s['elapsed_minutes']['median']:.1f} | {s['peak_memory_gib']['max']:.2f} | "
            f"{s['gpu_hours_total']:.1f} | {s['runs_sharing_gpu']} (max {s['max_concurrent_on_host']}) |"
        )
    args.output_markdown.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
