#!/usr/bin/env python3
"""Recount the strict-route decisions of the paper from the released per-image files.

Usage: python scripts/check_per_image_outputs.py <per_image_outputs directory>

Reads shiftsafe/mixed/shift-*-decisions.npz of every run (the primary mixed target
pool, shift 0 = source condition excluded) and compares the number of automatic
decisions with the counts stated in the paper: 12 of 30,700 on RobustAD (30 runs)
and 0 of 5,700 on AeBAD-S (6 runs).
"""
import sys
from pathlib import Path

import numpy as np

EXPECTED = {"RobustAD": (30, 12, 30700), "AeBAD-S": (6, 0, 5700)}


def main() -> None:
    root = Path(sys.argv[1])
    counts = {name: [0, 0, 0] for name in EXPECTED}
    for mixed in sorted(root.rglob("shiftsafe/mixed")):
        key = "AeBAD-S" if "aebad_s" in mixed.parts[-3] else "RobustAD"
        counts[key][0] += 1
        for path in sorted(mixed.glob("shift-*-decisions.npz")):
            if path.name.startswith("shift-0-"):
                continue
            review = np.load(path)["full_review"]
            counts[key][1] += int((~review).sum())
            counts[key][2] += int(review.size)
    for key, expected in EXPECTED.items():
        got = tuple(counts[key])
        print(f"{key}: {got[0]} runs, {got[1]} automatic of {got[2]} target decisions "
              f"(paper: {expected}) {'OK' if got == expected else 'MISMATCH'}")
    if any(tuple(counts[k]) != v for k, v in EXPECTED.items()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
