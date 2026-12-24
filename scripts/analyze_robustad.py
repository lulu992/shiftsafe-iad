#!/usr/bin/env python3
"""Create a traceable RobustAD summary from one or more result artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from shiftsafe_iad.analysis import summarize_result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("results", nargs="+", type=Path)
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    summaries: list[dict[str, Any]] = []
    for path in args.results:
        payload = json.loads(path.read_text(encoding="utf-8"))
        summary = summarize_result(payload)
        summary["source_artifact"] = str(path.resolve())
        summaries.append(summary)

    output = {
        "metric_definition": {
            "ard": "mean_i min(0, target_i - source)",
            "relative_ard_percent": (
                "100 * mean_i min(0, (target_i - source) / source); "
                "additional diagnostic, not the RobustAD paper metric"
            ),
        },
        "runs": summaries,
    }
    rendered = json.dumps(output, indent=2) + "\n"
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        temporary = args.output.with_suffix(args.output.suffix + ".tmp")
        temporary.write_text(rendered, encoding="utf-8")
        temporary.replace(args.output)
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
