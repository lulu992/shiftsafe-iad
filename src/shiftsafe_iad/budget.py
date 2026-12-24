"""Validate the experiment budget before paid work starts."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class BudgetVerdict:
    planned_cost: float
    remaining_buffer: float
    within_limit: bool
    worker_count: int
    parallel_hourly_rate: float
    planned_wall_hours: float


def evaluate_budget(config: dict) -> BudgetVerdict:
    hourly_rate = float(config["hourly_rate"])
    planned_hours = float(config["planned_hours"])
    hard_limit = float(config["hard_limit"])
    worker_count = int(config.get("worker_count", 1))
    phase_hours = sum(float(value) for value in config["phases"].values())

    if worker_count < 1:
        raise ValueError("worker_count must be at least 1.")

    if abs(phase_hours - planned_hours) > 1e-9:
        raise ValueError(
            f"Phase hours ({phase_hours}) do not equal planned hours ({planned_hours})."
        )

    planned_cost = round(hourly_rate * planned_hours, 2)
    remaining_buffer = round(hard_limit - planned_cost, 2)
    return BudgetVerdict(
        planned_cost=planned_cost,
        remaining_buffer=remaining_buffer,
        within_limit=planned_cost <= hard_limit,
        worker_count=worker_count,
        parallel_hourly_rate=round(hourly_rate * worker_count, 2),
        planned_wall_hours=round(planned_hours / worker_count, 2),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    verdict = evaluate_budget(config)
    print(json.dumps(verdict.__dict__, indent=2))
    return 0 if verdict.within_limit else 2


if __name__ == "__main__":
    raise SystemExit(main())
