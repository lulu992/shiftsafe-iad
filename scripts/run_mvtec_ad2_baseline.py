#!/usr/bin/env python3
"""Train a baseline per category and evaluate MVTec AD 2 public test data."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import os
import platform
import shlex
import sys
from time import monotonic
from typing import Any

import torch
from lightning import seed_everything

os.environ.setdefault("TIMM_USE_OLD_CACHE", "1")

from anomalib import __version__ as anomalib_version
from anomalib.engine import Engine

from shiftsafe_iad.data import build_mvtec_ad2_folder

from run_aebad_s_baseline import (  # noqa: E402
    CONDITIONS as _UNUSED_CONDITIONS,
    ImageScoreCapture,
    TrainProgress,
    atomic_json,
    build_model,
    git_commit,
    json_value,
    project_tree_sha256,
)


CATEGORIES = (
    "can",
    "fabric",
    "fruit_jelly",
    "rice",
    "sheet_metal",
    "vial",
    "wallplugs",
    "walnuts",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dataset-root",
        type=Path,
        default=Path("/workspace/datasets/MVTec-AD-2"),
    )
    parser.add_argument(
        "--imagenette-root",
        type=Path,
        default=Path("/workspace/datasets/imagenette2"),
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path("/workspace/shiftsafe-runs/mvtec-ad-2"),
    )
    parser.add_argument(
        "--detector",
        choices=("efficientad_s", "patchcore"),
        required=True,
    )
    parser.add_argument("--categories", nargs="+", choices=CATEGORIES)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-steps", type=int, default=5_000)
    parser.add_argument("--num-workers", type=int, default=4)
    parser.add_argument("--val-split-ratio", type=float, default=0.2)
    parser.add_argument("--artifact-type", default="external_validation_pilot")
    return parser.parse_args()


def run_category(args: argparse.Namespace, category: str, manifest: dict[str, Any]):
    seed_everything(args.seed, workers=True)
    torch.set_float32_matmul_precision("highest")
    split_tag = int(round(100 * args.val_split_ratio))
    steps_tag = f"-steps{args.max_steps}" if args.detector == "efficientad_s" else ""
    run_id = f"{args.detector}-mvtec-ad2-{category}-seed{args.seed}-v{split_tag}{steps_tag}"
    run_dir = args.output_root / run_id
    result_path = run_dir / "result.json"
    started_at = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "artifact_type": args.artifact_type,
        "status": "running",
        "run_id": run_id,
        "started_at": started_at.isoformat(),
        "command": shlex.join(sys.argv),
        "worker_hostname": platform.node(),
        "pid": os.getpid(),
        "gpu": torch.cuda.get_device_name(0),
        "torch": torch.__version__,
        "cuda": torch.version.cuda,
        "anomalib": anomalib_version,
        "project_commit": git_commit(),
        "project_tree_sha256": project_tree_sha256(),
        "dataset_id": "mvtec_ad_2",
        "dataset_manifest": manifest,
        "detector": args.detector,
        "category": category,
        "seed": args.seed,
        "val_split_mode": "from_train",
        "val_split_ratio": args.val_split_ratio,
        "max_steps": args.max_steps if args.detector == "efficientad_s" else None,
        "reported_metric_score_space": "anomalib_postprocessed_clipped_0_1",
        "scores_file_score_space": "raw_pre_postprocessor_pred_score",
        "results": [],
    }
    atomic_json(result_path, payload)

    datamodule = build_mvtec_ad2_folder(
        args.dataset_root,
        category,
        include_masks=False,
        train_batch_size=1,
        eval_batch_size=1,
        num_workers=args.num_workers,
        seed=args.seed,
        val_split_mode="from_train",
        val_split_ratio=args.val_split_ratio,
    )
    score_capture = ImageScoreCapture()
    model = build_model(args)
    callbacks = []
    if args.detector == "efficientad_s":
        callbacks.append(TrainProgress(run_dir / "progress.json", args.max_steps))
    engine = Engine(
        default_root_dir=run_dir / "lightning",
        accelerator="gpu",
        devices=1,
        precision="32-true",
        max_steps=args.max_steps if args.detector == "efficientad_s" else -1,
        max_epochs=1 if args.detector == "patchcore" else None,
        limit_val_batches=0,
        num_sanity_val_steps=0,
        logger=False,
        deterministic="warn",
        enable_progress_bar=False,
        callbacks=callbacks,
    )

    torch.cuda.reset_peak_memory_stats()
    training_timer = monotonic()
    engine.fit(model=model, datamodule=datamodule)
    training_seconds = monotonic() - training_timer
    if args.detector == "efficientad_s":
        model.eval()
        quantiles = model.map_norm_quantiles(datamodule.train_dataloader())
        model.model.quantiles.update(quantiles)
        for callback in callbacks:
            if callback in engine.trainer.callbacks:
                engine.trainer.callbacks.remove(callback)

    checkpoint_path = run_dir / "checkpoints" / "final.ckpt"
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    engine.trainer.save_checkpoint(checkpoint_path)
    engine.trainer.callbacks.insert(0, score_capture)

    score_capture.reset()
    test_timer = monotonic()
    metrics = engine.test(model=model, datamodule=datamodule, verbose=False)
    test_seconds = monotonic() - test_timer
    score_path = run_dir / "scores" / "test-public.jsonl"
    score_path.parent.mkdir(parents=True, exist_ok=True)
    score_path.write_text(
        "".join(json.dumps(row) + "\n" for row in score_capture.rows),
        encoding="utf-8",
    )
    result = {
        "split": "test_public",
        "test_seconds": round(test_seconds, 3),
        "num_images": len(score_capture.rows),
        "metrics": json_value(metrics),
        "scores_file": str(score_path),
    }
    elapsed_seconds = (datetime.now(timezone.utc) - started_at).total_seconds()
    payload.update(
        {
            "status": "complete",
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "elapsed_seconds": round(elapsed_seconds, 3),
            "training_seconds": round(training_seconds, 3),
            "peak_memory_mib": round(torch.cuda.max_memory_allocated() / 1024**2, 2),
            "checkpoint": str(checkpoint_path),
            "results": [result],
        }
    )
    atomic_json(result_path, payload)
    return payload


def main() -> int:
    args = parse_args()
    for path in (args.dataset_root, args.output_root):
        if not str(path.resolve()).startswith("/workspace/"):
            raise SystemExit(f"Remote path must stay under /workspace: {path}")
    if args.detector == "efficientad_s" and args.max_steps <= 0:
        raise SystemExit("--max-steps must be positive.")
    if not 0 < args.val_split_ratio < 1:
        raise SystemExit("--val-split-ratio must be between 0 and 1.")
    if not torch.cuda.is_available():
        raise SystemExit("CUDA is unavailable.")
    manifest_path = args.dataset_root / ".provisioning-manifest.json"
    if not manifest_path.is_file():
        raise SystemExit("MVTec AD 2 provisioning manifest is missing.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    categories = list(dict.fromkeys(args.categories or CATEGORIES))
    results = [run_category(args, category, manifest) for category in categories]
    print(json.dumps({"status": "complete", "results": results}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
