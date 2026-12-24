#!/usr/bin/env python3
"""Train PatchCore once and evaluate every RobustAD shift for a category."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import shlex
import subprocess
import sys
from time import monotonic
from typing import Any

import torch
from lightning import Callback, seed_everything

# Timm otherwise prioritizes its Hugging Face mirror over a verified cached
# torchvision URL checkpoint, even when that checkpoint is already present.
os.environ.setdefault("TIMM_USE_OLD_CACHE", "1")

from anomalib import __version__ as anomalib_version
from anomalib.engine import Engine
from anomalib.metrics import AUPRO, AUROC, Evaluator
from anomalib.models import Patchcore

from shiftsafe_iad.data import build_anomalib_folder, resolve_domain


SHIFT_COUNTS = {"metal_parts": 7, "pcb": 6, "piled_bags": 6, "aebad_s": 4}


REMOTE_ROOT = os.environ.get("SHIFTSAFE_REMOTE_ROOT", "/workspace").rstrip("/") + "/"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dataset-root",
        type=Path,
        default=Path("/workspace/datasets/RobustAD"),
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path("/workspace/shiftsafe-runs/patchcore-baseline"),
    )
    parser.add_argument("--category", choices=tuple(SHIFT_COUNTS), required=True)
    parser.add_argument("--shifts", nargs="+", type=int)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--num-workers", type=int, default=4)
    parser.add_argument("--val-split-ratio", type=float, default=0.2)
    parser.add_argument("--coreset-sampling-ratio", type=float, default=0.1)
    parser.add_argument("--num-neighbors", type=int, default=9)
    parser.add_argument(
        "--artifact-type",
        choices=("functional_test", "baseline_pilot", "comparison_ready"),
        default="comparison_ready",
    )
    return parser.parse_args()


def json_value(value: Any) -> Any:
    if isinstance(value, torch.Tensor):
        value = value.detach().cpu()
        return value.item() if value.numel() == 1 else value.tolist()
    if hasattr(value, "item"):
        return value.item()
    if isinstance(value, dict):
        return {str(key): json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_value(item) for item in value]
    return value


def project_tree_sha256() -> str:
    project_root = Path(__file__).resolve().parents[1]
    files = [
        path
        for root_name in ("configs", "docs", "scripts", "src", "tests")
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


def git_commit() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def tensor_list(value: Any) -> list[Any]:
    if isinstance(value, torch.Tensor):
        return value.detach().cpu().reshape(-1).tolist()
    if isinstance(value, (list, tuple)):
        return list(value)
    return [value]


class ImageScoreCapture(Callback):
    def __init__(self) -> None:
        self.rows: list[dict[str, Any]] = []

    def reset(self) -> None:
        self.rows = []

    def on_test_batch_end(
        self,
        trainer: Any,
        pl_module: Any,
        outputs: Any,
        batch: Any,
        batch_idx: int,
        dataloader_idx: int = 0,
    ) -> None:
        del trainer, pl_module, batch, batch_idx, dataloader_idx
        paths = tensor_list(outputs.image_path)
        labels = tensor_list(outputs.gt_label)
        scores = tensor_list(outputs.pred_score)
        if not (len(paths) == len(labels) == len(scores)):
            raise RuntimeError("Mismatched per-image output lengths.")
        self.rows.extend(
            {
                "image_path": str(path),
                "gt_label": int(label),
                "pred_score": float(score),
            }
            for path, label, score in zip(paths, labels, scores, strict=True)
        )


def evaluator_for(category: str) -> Evaluator:
    metrics = [AUROC(fields=["pred_score", "gt_label"], prefix="image_")]
    if resolve_domain("/tmp/RobustAD", category, 0).mask_dir is not None:
        metrics.extend(
            [
                AUROC(fields=["anomaly_map", "gt_mask"], prefix="pixel_"),
                AUPRO(fields=["anomaly_map", "gt_mask"], prefix="pixel_"),
            ]
        )
    return Evaluator(test_metrics=metrics, compute_on_cpu=True)


def main() -> int:
    args = parse_args()
    for path in (args.dataset_root, args.output_root):
        if not str(path.resolve()).startswith(REMOTE_ROOT):
            raise SystemExit(f"Remote path must stay under {REMOTE_ROOT}: {path}")
    if not torch.cuda.is_available():
        raise SystemExit("CUDA is unavailable.")
    if not 0 < args.val_split_ratio < 1:
        raise SystemExit("--val-split-ratio must be between 0 and 1.")
    shifts = args.shifts or list(range(SHIFT_COUNTS[args.category]))
    if any(not 0 <= shift < SHIFT_COUNTS[args.category] for shift in shifts):
        raise SystemExit(f"Invalid shifts for {args.category}: {shifts}")
    shifts = list(dict.fromkeys(shifts))

    seed_everything(args.seed, workers=True)
    run_id = f"patchcore-{args.category}-seed{args.seed}-v{round(100 * args.val_split_ratio)}"
    run_dir = args.output_root / run_id
    result_path = run_dir / "result.json"
    source_commit_path = args.dataset_root / ".source-commit"
    if not source_commit_path.is_file():
        raise SystemExit("RobustAD is incomplete: .source-commit is missing.")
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
        "dataset_commit": source_commit_path.read_text(encoding="utf-8").strip(),
        "category": args.category,
        "shifts": shifts,
        "seed": args.seed,
        "val_split_mode": "from_train",
        "val_split_ratio": args.val_split_ratio,
        "backbone": "wide_resnet50_2.tv_in1k",
        "layers": ["layer2", "layer3"],
        "coreset_sampling_ratio": args.coreset_sampling_ratio,
        "num_neighbors": args.num_neighbors,
        "precision": "float32",
        "reported_metric_score_space": "anomalib_postprocessed_clipped_0_1",
        "scores_file_score_space": "raw_pre_postprocessor_pred_score",
        "results": [],
    }
    atomic_json(result_path, payload)

    train_datamodule = build_anomalib_folder(
        args.dataset_root,
        args.category,
        shifts[0],
        train_batch_size=1,
        eval_batch_size=1,
        num_workers=args.num_workers,
        seed=args.seed,
        val_split_mode="from_train",
        val_split_ratio=args.val_split_ratio,
    )
    score_capture = ImageScoreCapture()
    model = Patchcore(
        backbone="wide_resnet50_2.tv_in1k",
        layers=("layer2", "layer3"),
        pre_trained=True,
        coreset_sampling_ratio=args.coreset_sampling_ratio,
        num_neighbors=args.num_neighbors,
        precision="float32",
        evaluator=evaluator_for(args.category),
        visualizer=False,
    )
    engine = Engine(
        default_root_dir=run_dir / "lightning",
        accelerator="gpu",
        devices=1,
        max_epochs=1,
        limit_val_batches=0,
        num_sanity_val_steps=0,
        logger=False,
        # AUPRO relies on a CUDA cumsum that has no strict deterministic
        # implementation in PyTorch 2.5. Warn instead of aborting evaluation.
        deterministic="warn",
        enable_progress_bar=False,
    )

    torch.cuda.reset_peak_memory_stats()
    training_timer = monotonic()
    engine.fit(model=model, datamodule=train_datamodule)
    training_seconds = monotonic() - training_timer
    checkpoint_path = run_dir / "checkpoints" / "final.ckpt"
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    engine.trainer.save_checkpoint(checkpoint_path)
    engine.trainer.callbacks.insert(0, score_capture)

    shift_results = []
    for shift in shifts:
        test_datamodule = build_anomalib_folder(
            args.dataset_root,
            args.category,
            shift,
            train_batch_size=1,
            eval_batch_size=1,
            num_workers=args.num_workers,
            seed=args.seed,
            val_split_mode="from_train",
            val_split_ratio=args.val_split_ratio,
        )
        score_capture.reset()
        timer = monotonic()
        metrics = engine.test(model=model, datamodule=test_datamodule, verbose=False)
        test_seconds = monotonic() - timer
        score_path = run_dir / "scores" / f"shift-{shift}.jsonl"
        score_path.parent.mkdir(parents=True, exist_ok=True)
        score_path.write_text(
            "".join(json.dumps(row) + "\n" for row in score_capture.rows),
            encoding="utf-8",
        )
        shift_results.append(
            {
                "shift": shift,
                "test_seconds": round(test_seconds, 3),
                "num_images": len(score_capture.rows),
                "metrics": json_value(metrics),
                "scores_file": str(score_path),
            }
        )
        payload["results"] = shift_results
        atomic_json(result_path, payload)

    payload.update(
        {
            "status": "complete",
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "elapsed_seconds": round(
                (datetime.now(timezone.utc) - started_at).total_seconds(), 3
            ),
            "training_seconds": round(training_seconds, 3),
            "peak_memory_mib": round(
                torch.cuda.max_memory_allocated() / 1024**2,
                2,
            ),
            "checkpoint": str(checkpoint_path),
            "results": shift_results,
        }
    )
    atomic_json(result_path, payload)
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
