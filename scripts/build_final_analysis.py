#!/usr/bin/env python3
"""Validate the frozen 18-run matrix and rebuild all paper analyses."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys


DETECTORS = ("efficientad-s-baseline", "patchcore")
CATEGORIES = ("metal_parts", "pcb", "piled_bags")
SEEDS = (42, 123, 2026)
POOL_PATHS = {
    "mixed": Path("shiftsafe/mixed/result.json"),
    "score_trimmed": Path("shiftsafe/score-trimmed-f50/result.json"),
    "oracle_normal": Path("shiftsafe/oracle-normal/result.json"),
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path("results/final-collection"),
        help="Directory containing one subdirectory per frozen detector run.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("results/analysis/final-18"),
    )
    parser.add_argument("--bootstrap-repeats", type=int, default=10_000)
    parser.add_argument("--bootstrap-seed", type=int, default=20_260_719)
    parser.add_argument(
        "--seeds",
        type=lambda text: tuple(int(item) for item in text.split(",")),
        default=SEEDS,
        help="Comma-separated training seeds expected in --root (default: 42,123,2026).",
    )
    return parser.parse_args()


def expected_run_names(seeds: tuple[int, ...] = SEEDS) -> set[str]:
    names: set[str] = set()
    for detector in DETECTORS:
        suffix = "-v20-qtrain" if detector.startswith("efficientad") else "-v20"
        for category in CATEGORIES:
            for seed in seeds:
                names.add(f"{detector}-{category}-seed{seed}{suffix}")
    return names


def load_complete(path: Path) -> dict[str, object]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("status") != "complete":
        raise ValueError(f"Incomplete artifact: {path}")
    return payload


def validate_matrix(
    root: Path, seeds: tuple[int, ...] = SEEDS
) -> tuple[list[Path], dict[str, list[Path]]]:
    if not root.is_dir():
        raise FileNotFoundError(f"Frozen result root is absent: {root}")

    expected = expected_run_names(seeds)
    actual = {path.name for path in root.iterdir() if path.is_dir()}
    missing = sorted(expected - actual)
    unexpected = sorted(actual - expected)
    if missing or unexpected:
        raise ValueError(
            "Frozen run matrix mismatch. "
            f"Missing={missing or 'none'}; unexpected={unexpected or 'none'}"
        )

    detectors: list[Path] = []
    calibrations = {mode: [] for mode in POOL_PATHS}
    for run_name in sorted(expected):
        run_dir = root / run_name
        detector_path = run_dir / "result.json"
        detector = load_complete(detector_path)
        if detector.get("run_id") != run_name:
            raise ValueError(
                f"Run ID mismatch in {detector_path}: {detector.get('run_id')!r}"
            )
        detectors.append(detector_path)

        for mode, relative in POOL_PATHS.items():
            calibration_path = run_dir / relative
            calibration = load_complete(calibration_path)
            if calibration.get("run_id") != run_name:
                raise ValueError(
                    f"Run ID mismatch in {calibration_path}: "
                    f"{calibration.get('run_id')!r}"
                )
            if calibration.get("target_pool_mode") != mode:
                raise ValueError(
                    f"Target-pool mismatch in {calibration_path}: "
                    f"{calibration.get('target_pool_mode')!r} != {mode!r}"
                )
            if mode == "mixed":
                repeats = calibration.get("randomized_conformal", {}).get("repeats")
                if repeats != 256:
                    raise ValueError(
                        f"Expected 256 randomized repeats in {calibration_path}, "
                        f"got {repeats!r}"
                    )
            calibrations[mode].append(calibration_path)

    return detectors, calibrations


def repeated_flags(flag: str, paths: list[Path]) -> list[str]:
    values: list[str] = []
    for path in paths:
        values.extend((flag, str(path)))
    return values


def run_script(repo: Path, script: str, args: list[str]) -> None:
    command = [sys.executable, str(repo / "scripts" / script), *args]
    print(f"[analysis] {script}")
    subprocess.run(
        command,
        cwd=repo,
        check=True,
        stdout=subprocess.DEVNULL,
    )


def main() -> int:
    args = parse_args()
    repo = Path(__file__).resolve().parents[1]
    root = (repo / args.root).resolve() if not args.root.is_absolute() else args.root
    output = (
        (repo / args.output_dir).resolve()
        if not args.output_dir.is_absolute()
        else args.output_dir
    )
    output.mkdir(parents=True, exist_ok=True)

    detectors, calibrations = validate_matrix(root, args.seeds)
    mixed = calibrations["mixed"]
    all_pools = [
        path
        for mode in ("mixed", "score_trimmed", "oracle_normal")
        for path in calibrations[mode]
    ]
    detector_args = repeated_flags("--detector", detectors)
    mixed_args = repeated_flags("--calibration", mixed)
    all_pool_args = repeated_flags("--calibration", all_pools)
    root_args = ["--root", str(root)]

    run_script(
        repo,
        "summarize_experiments.py",
        [*detector_args, *mixed_args, "--output", str(output / "summary.json")],
    )
    common_bootstrap = [
        "--bootstrap-repeats",
        str(args.bootstrap_repeats),
        "--bootstrap-seed",
        str(args.bootstrap_seed),
    ]
    run_script(
        repo,
        "analyze_repeated_results.py",
        [
            *detector_args,
            *mixed_args,
            *common_bootstrap,
            "--output",
            str(output / "repeated.json"),
        ],
    )
    run_script(
        repo,
        "analyze_repeated_results.py",
        [
            *detector_args,
            *all_pool_args,
            *common_bootstrap,
            "--output",
            str(output / "target-pools.json"),
        ],
    )
    run_script(
        repo,
        "extract_risk_coverage_rows.py",
        [*mixed_args, "--output", str(output / "risk-coverage-rows.json")],
    )
    run_script(
        repo,
        "analyze_matched_review_controls.py",
        [
            *root_args,
            "--output-json",
            str(output / "matched-review.json"),
            "--output-markdown",
            str(output / "matched-review.md"),
        ],
    )
    run_script(
        repo,
        "analyze_gate_ablation.py",
        [
            *root_args,
            "--output-json",
            str(output / "gate-ablation.json"),
            "--output-markdown",
            str(output / "gate-ablation.md"),
        ],
    )
    run_script(
        repo,
        "analyze_failure_predictiveness.py",
        [
            *root_args,
            "--bootstrap-replicates",
            str(args.bootstrap_repeats),
            "--seed",
            str(args.bootstrap_seed),
            "--output-json",
            str(output / "failure-predictiveness.json"),
            "--output-markdown",
            str(output / "failure-predictiveness.md"),
        ],
    )
    run_script(
        repo,
        "analyze_review_reasons.py",
        [*root_args, "--output", str(output / "review-reasons.json")],
    )

    print(
        f"Validated {len(detectors)} detector runs and "
        f"{sum(len(paths) for paths in calibrations.values())} calibration runs."
    )
    print(f"Final analyses written to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
