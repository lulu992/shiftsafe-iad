#!/usr/bin/env python3
"""Aggregate mutually exclusive manual-review reasons from primary runs."""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
from typing import Any

import numpy as np

from shiftsafe_iad.calibration.review import review_reason_breakdown


EXCLUSIVE_KEYS = (
    "none",
    "resolution_only",
    "ess_only",
    "local_support_only",
    "resolution_ess",
    "resolution_local_support",
    "ess_local_support",
    "resolution_ess_local_support",
)
REASON_KEYS = ("resolution", "ess", "local_support")
STRATA_KEYS = ("all", "normal", "anomalous")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        action="append",
        type=Path,
        required=True,
        help="Root containing RUN_ID/shiftsafe/mixed/result.json artifacts.",
    )
    parser.add_argument("--output", type=Path, required=True)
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


def validate_primary(payload: dict[str, Any], path: Path) -> None:
    expected = {
        "status": "complete",
        "target_pool_mode": "mixed",
        "alpha": 0.05,
        "weight_clip": [0.05, 20.0],
    }
    for key, value in expected.items():
        if payload.get(key) != value:
            raise ValueError(
                f"Primary-run contract mismatch for {key} in {path}: "
                f"{payload.get(key)!r} != {value!r}"
            )
    if payload.get("analysis_tag") not in (None, ""):
        raise ValueError(f"Sensitivity result supplied as a primary run: {path}")
    repeats = payload.get("randomized_conformal", {}).get("repeats")
    if repeats != 256:
        raise ValueError(f"Expected 256 randomization repeats in {path}, got {repeats}.")


def breakdown_from_artifact(
    shift: dict[str, Any],
    result_path: Path,
) -> tuple[dict[str, Any], str]:
    embedded = shift.get("review_reason_breakdown")
    if embedded is not None:
        return embedded, "embedded_result_json"

    decision_path = result_path.parent / f"shift-{int(shift['shift'])}-decisions.npz"
    if not decision_path.is_file():
        raise FileNotFoundError(
            f"Review breakdown absent and decision artifact unavailable: {decision_path}"
        )
    with np.load(decision_path, allow_pickle=False) as archive:
        required = {
            "gt_label",
            "common_resolution_review",
            "ess_review",
            "support_review",
            "full_review",
        }
        missing = required.difference(archive.files)
        if missing:
            raise ValueError(f"Missing decision arrays in {decision_path}: {sorted(missing)}")
        breakdown = review_reason_breakdown(
            archive["gt_label"],
            archive["common_resolution_review"],
            archive["ess_review"],
            archive["support_review"],
            full_review=archive["full_review"],
        )
    return breakdown, "decision_npz_reconstruction"


def pooled_breakdown(breakdowns: list[dict[str, Any]]) -> dict[str, Any]:
    if not breakdowns:
        raise ValueError("Cannot pool an empty review-breakdown collection.")
    strata: dict[str, Any] = {}
    for stratum_name in STRATA_KEYS:
        inputs = [item["strata"][stratum_name] for item in breakdowns]
        denominator = sum(int(item["denominator"]) for item in inputs)
        reviewed_count = sum(int(item["reviewed_count"]) for item in inputs)
        marginal = {}
        for reason in REASON_KEYS:
            count = sum(int(item["marginal"][reason]["count"]) for item in inputs)
            marginal[reason] = {
                "count": count,
                "rate": float(count / denominator) if denominator else None,
            }
        exclusive = {}
        for combination in EXCLUSIVE_KEYS:
            count = sum(
                int(item["exclusive"][combination]["count"]) for item in inputs
            )
            exclusive[combination] = {
                "count": count,
                "rate": float(count / denominator) if denominator else None,
            }
        if sum(item["count"] for item in exclusive.values()) != denominator:
            raise RuntimeError("Pooled exclusive counts do not partition the stratum.")
        if reviewed_count != denominator - exclusive["none"]["count"]:
            raise RuntimeError("Pooled review union is inconsistent with exclusive counts.")
        strata[stratum_name] = {
            "denominator": denominator,
            "reviewed_count": reviewed_count,
            "reviewed_rate": (
                float(reviewed_count / denominator) if denominator else None
            ),
            "marginal": marginal,
            "exclusive": exclusive,
        }
    return {
        "schema_version": 1,
        "reason_order": list(REASON_KEYS),
        "union_definition": "resolution OR ess OR local_support",
        "aggregation": "pooled image counts across target shifts",
        "strata": strata,
    }


def find_results(roots: list[Path]) -> list[Path]:
    paths = {
        path.resolve()
        for root in roots
        for path in root.rglob("result.json")
        if path.parent.name == "mixed" and path.parent.parent.name == "shiftsafe"
    }
    if not paths:
        raise FileNotFoundError("No primary shiftsafe/mixed/result.json artifacts found.")
    return sorted(paths)


def main() -> int:
    args = parse_args()
    rows: list[dict[str, Any]] = []
    seen: set[tuple[str, int]] = set()
    for path in find_results(args.root):
        payload = json.loads(path.read_text(encoding="utf-8"))
        validate_primary(payload, path)
        run_id = str(payload["run_id"])
        detector = detector_name(run_id)
        category = category_name(run_id)
        seed = int(payload["randomized_conformal"]["base_seed"])
        for shift in payload["shifts"]:
            shift_id = int(shift["shift"])
            if shift_id == 0:
                continue
            identity = (run_id, shift_id)
            if identity in seen:
                raise ValueError(f"Duplicate run/shift artifact: {identity}")
            seen.add(identity)
            breakdown, source = breakdown_from_artifact(shift, path)
            rows.append(
                {
                    "result_path": str(path),
                    "run_id": run_id,
                    "detector": detector,
                    "category": category,
                    "seed": seed,
                    "shift": shift_id,
                    "breakdown_source": source,
                    "review_reason_breakdown": breakdown,
                }
            )

    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[(row["detector"], row["category"])].append(row)
    summaries = []
    for (detector, category), group in sorted(grouped.items()):
        summaries.append(
            {
                "detector": detector,
                "category": category,
                "run_ids": sorted({row["run_id"] for row in group}),
                "seeds": sorted({int(row["seed"]) for row in group}),
                "target_shift_rows": len(group),
                "review_reason_breakdown": pooled_breakdown(
                    [row["review_reason_breakdown"] for row in group]
                ),
            }
        )

    payload = {
        "artifact_type": "manual_review_reason_analysis",
        "status": "complete",
        "primary_contract": {
            "target_pool_mode": "mixed",
            "analysis_tag": None,
            "alpha": 0.05,
            "weight_clip": [0.05, 20.0],
            "randomization_repeats": 256,
            "shifts": "target only (shift > 0)",
        },
        "result_file_count": len({row["result_path"] for row in rows}),
        "target_shift_row_count": len(rows),
        "rows": rows,
        "group_summaries": summaries,
        "overall": pooled_breakdown(
            [row["review_reason_breakdown"] for row in rows]
        ),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_suffix(args.output.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    temporary.replace(args.output)
    print(
        json.dumps(
            {
                "output": str(args.output),
                "result_file_count": payload["result_file_count"],
                "target_shift_row_count": len(rows),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
