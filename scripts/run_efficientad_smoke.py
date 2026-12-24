#!/usr/bin/env python3
"""Run a traceable, non-claim EfficientAD-S smoke experiment on RobustAD."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
from time import monotonic
from typing import Any

import torch
from lightning import seed_everything

from anomalib import __version__ as anomalib_version
from anomalib.engine import Engine
from anomalib.models import EfficientAd

from shiftsafe_iad.data import build_anomalib_folder


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dataset-root",
        type=Path,
        default=Path("/workspace/datasets/RobustAD"),
    )
    parser.add_argument(
        "--imagenette-root",
        type=Path,
        default=Path("/workspace/datasets/imagenette2"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("/workspace/shiftsafe-runs/efficientad-smoke.json"),
    )
    parser.add_argument(
        "--run-root",
        type=Path,
        default=Path("/workspace/shiftsafe-runs/efficientad-smoke"),
    )
    parser.add_argument(
        "--category",
        choices=("metal_parts", "pcb", "piled_bags"),
        default="metal_parts",
    )
    parser.add_argument("--shift", type=int, default=0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--train-batches", type=int, default=2)
    parser.add_argument("--test-batches", type=int, default=2)
    parser.add_argument(
        "--full-test",
        action="store_true",
        help="Evaluate the complete target split instead of a batch limit.",
    )
    parser.add_argument("--num-workers", type=int, default=4)
    return parser.parse_args()


def json_value(value: Any) -> Any:
    if isinstance(value, torch.Tensor):
        return value.detach().cpu().item() if value.numel() == 1 else value.tolist()
    if hasattr(value, "item"):
        return value.item()
    if isinstance(value, dict):
        return {str(key): json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_value(item) for item in value]
    return value


def git_commit() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def project_tree_sha256() -> str:
    project_root = Path(__file__).resolve().parents[1]
    included_roots = ("configs", "docs", "scripts", "src", "tests")
    files = [
        path
        for root_name in included_roots
        for path in (project_root / root_name).rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    ]
    files.extend(
        path
        for path in (
            project_root / "AGENTS.md",
            project_root / "README.md",
            project_root / "pyproject.toml",
        )
        if path.is_file()
    )
    digest = hashlib.sha256()
    for path in sorted(files):
        digest.update(path.relative_to(project_root).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def main() -> int:
    args = parse_args()
    if not str(args.dataset_root.resolve()).startswith("/workspace/"):
        raise SystemExit("Dataset must remain under /workspace.")
    source_commit_path = args.dataset_root / ".source-commit"
    if not source_commit_path.is_file():
        raise SystemExit(
            "RobustAD is not fully provisioned: .source-commit is missing."
        )
    if not torch.cuda.is_available():
        raise SystemExit("CUDA is unavailable.")

    seed_everything(args.seed, workers=True)
    datamodule = build_anomalib_folder(
        args.dataset_root,
        args.category,
        args.shift,
        train_batch_size=1,
        eval_batch_size=1,
        num_workers=args.num_workers,
        seed=args.seed,
    )
    model = EfficientAd(
        imagenet_dir=args.imagenette_root,
        model_size="small",
    )
    test_batch_limit: int | float = 1.0 if args.full_test else args.test_batches
    engine = Engine(
        default_root_dir=args.run_root,
        accelerator="gpu",
        devices=1,
        max_epochs=1,
        limit_train_batches=args.train_batches,
        limit_val_batches=0,
        limit_test_batches=test_batch_limit,
        num_sanity_val_steps=0,
        logger=False,
        deterministic=True,
    )

    torch.cuda.reset_peak_memory_stats()
    started_at = datetime.now(timezone.utc)
    timer = monotonic()
    engine.fit(model=model, datamodule=datamodule)
    metrics = engine.test(model=model, datamodule=datamodule, verbose=False)
    elapsed = monotonic() - timer

    payload = {
        "artifact_type": "smoke_only_not_for_paper_claims",
        "started_at": started_at.isoformat(),
        "elapsed_seconds": round(elapsed, 3),
        "worker_hostname": platform.node(),
        "gpu": torch.cuda.get_device_name(0),
        "torch": torch.__version__,
        "cuda": torch.version.cuda,
        "anomalib": anomalib_version,
        "project_commit": git_commit(),
        "project_tree_sha256": project_tree_sha256(),
        "dataset_commit": source_commit_path.read_text(encoding="utf-8").strip(),
        "category": args.category,
        "shift": args.shift,
        "seed": args.seed,
        "train_batches": args.train_batches,
        "test_batches": "all" if args.full_test else args.test_batches,
        "peak_memory_mib": round(torch.cuda.max_memory_allocated() / 1024**2, 2),
        "metrics": json_value(metrics),
        "pid": os.getpid(),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
