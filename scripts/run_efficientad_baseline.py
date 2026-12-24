#!/usr/bin/env python3
"""Train EfficientAD-S once and evaluate every RobustAD shift for a category."""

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

from anomalib import __version__ as anomalib_version
from anomalib.engine import Engine
from anomalib.metrics import AUPRO, AUROC, Evaluator
from anomalib.models import EfficientAd

from shiftsafe_iad.data import build_anomalib_folder, resolve_domain
from shiftsafe_iad.models import (
    EfficientAdCrossNormQueue,
    EfficientAdSSPCABConv3,
    EfficientAdWTConvConv3,
)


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
        "--imagenette-root",
        type=Path,
        default=Path("/workspace/datasets/imagenette2"),
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path("/workspace/shiftsafe-runs/efficientad-baseline"),
    )
    parser.add_argument("--category", choices=tuple(SHIFT_COUNTS), required=True)
    parser.add_argument(
        "--shifts",
        nargs="+",
        type=int,
        help="Target shifts to evaluate. Omit to evaluate every shift.",
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-steps", type=int, default=70_000)
    parser.add_argument("--num-workers", type=int, default=4)
    parser.add_argument("--val-split-ratio", type=float, default=0.1)
    parser.add_argument(
        "--variant",
        choices=("baseline", "crossnorm_queue", "wtconv_conv3", "sspcab_conv3"),
        default="baseline",
    )
    parser.add_argument("--crossnorm-probability", type=float, default=0.5)
    parser.add_argument("--wtconv-kernel-size", type=int, default=5)
    parser.add_argument("--wtconv-levels", type=int, default=1)
    parser.add_argument("--sspcab-kernel-size", type=int, default=1)
    parser.add_argument("--sspcab-dilation", type=int, default=1)
    parser.add_argument("--sspcab-reduction-ratio", type=int, default=8)
    parser.add_argument("--sspcab-lambda", type=float, default=0.1)
    parser.add_argument(
        "--quantile-split",
        choices=("validation", "train"),
        default="validation",
        help="Normal split used only for EfficientAD map quantiles.",
    )
    parser.add_argument(
        "--artifact-type",
        choices=(
            "functional_test",
            "baseline_pilot",
            "module_pilot",
            "comparison_ready",
        ),
        default="baseline_pilot",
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
    """Capture compact per-image test outputs without retaining anomaly maps."""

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
        scores = tensor_list(outputs.pred_score)
        labels = tensor_list(outputs.gt_label)
        paths = tensor_list(outputs.image_path)
        if not (len(scores) == len(labels) == len(paths)):
            raise RuntimeError("Mismatched per-image output lengths.")
        self.rows.extend(
            {
                "image_path": str(path),
                "gt_label": int(label),
                "pred_score": float(score),
            }
            for path, label, score in zip(paths, labels, scores, strict=True)
        )


class TrainProgress(Callback):
    """Persist coarse training progress for detached remote runs."""

    def __init__(self, path: Path, max_steps: int, interval: int = 1_000) -> None:
        self.path = path
        self.max_steps = max_steps
        self.interval = interval
        self.started_at = monotonic()
        self.last_step = -1

    def on_train_batch_end(
        self,
        trainer: Any,
        pl_module: Any,
        outputs: Any,
        batch: Any,
        batch_idx: int,
    ) -> None:
        del pl_module, outputs, batch, batch_idx
        step = int(trainer.global_step)
        if step == self.last_step or (
            step < self.max_steps and step % self.interval != 0
        ):
            return
        self.last_step = step
        elapsed = monotonic() - self.started_at
        steps_per_second = step / elapsed if elapsed > 0 else 0.0
        remaining = (
            (self.max_steps - step) / steps_per_second
            if steps_per_second > 0
            else None
        )
        atomic_json(
            self.path,
            {
                "global_step": step,
                "max_steps": self.max_steps,
                "fraction_complete": min(step / self.max_steps, 1.0),
                "elapsed_seconds": round(elapsed, 3),
                "estimated_remaining_seconds": (
                    None if remaining is None else round(remaining, 3)
                ),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            },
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


def validate_args(args: argparse.Namespace) -> list[int]:
    for path in (args.dataset_root, args.imagenette_root, args.output_root):
        if not str(path.resolve()).startswith(REMOTE_ROOT):
            raise SystemExit(f"Remote path must stay under {REMOTE_ROOT}: {path}")
    if not (0 < args.val_split_ratio < 1):
        raise SystemExit("--val-split-ratio must be between 0 and 1.")
    if args.max_steps <= 0:
        raise SystemExit("--max-steps must be positive.")
    if args.wtconv_kernel_size <= 0 or args.wtconv_kernel_size % 2 == 0:
        raise SystemExit("--wtconv-kernel-size must be a positive odd number.")
    if args.wtconv_levels <= 0:
        raise SystemExit("--wtconv-levels must be positive.")
    if args.sspcab_kernel_size <= 0:
        raise SystemExit("--sspcab-kernel-size must be positive.")
    if args.sspcab_dilation <= 0:
        raise SystemExit("--sspcab-dilation must be positive.")
    if not 0 < args.sspcab_reduction_ratio <= 256:
        raise SystemExit("--sspcab-reduction-ratio must be in [1, 256].")
    if args.sspcab_lambda < 0:
        raise SystemExit("--sspcab-lambda must be non-negative.")
    if args.artifact_type == "comparison_ready" and not (
        abs(args.val_split_ratio - 0.2) < 1e-9
        and args.quantile_split == "train"
    ):
        raise SystemExit(
            "comparison_ready runs require --val-split-ratio 0.2 "
            "--quantile-split train to preserve an independent calibration set."
        )
    shifts = args.shifts or list(range(SHIFT_COUNTS[args.category]))
    invalid = [shift for shift in shifts if not 0 <= shift < SHIFT_COUNTS[args.category]]
    if invalid:
        raise SystemExit(f"Invalid shifts for {args.category}: {invalid}")
    return list(dict.fromkeys(shifts))


def main() -> int:
    args = parse_args()
    shifts = validate_args(args)
    source_commit_path = args.dataset_root / ".source-commit"
    if not source_commit_path.is_file():
        raise SystemExit("RobustAD is incomplete: .source-commit is missing.")
    if not (args.imagenette_root / "train").is_dir():
        raise SystemExit("Imagenette training data is incomplete.")
    if not torch.cuda.is_available():
        raise SystemExit("CUDA is unavailable.")

    seed_everything(args.seed, workers=True)
    torch.set_float32_matmul_precision("highest")
    split_tag = int(round(100 * args.val_split_ratio))
    quantile_tag = "qval" if args.quantile_split == "validation" else "qtrain"
    run_id = (
        f"efficientad-s-{args.variant}-{args.category}-seed{args.seed}-"
        f"v{split_tag}-{quantile_tag}"
    )
    run_dir = args.output_root / run_id
    result_path = run_dir / "result.json"
    source_commit = source_commit_path.read_text(encoding="utf-8").strip()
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
        "dataset_commit": source_commit,
        "category": args.category,
        "shifts": shifts,
        "seed": args.seed,
        "max_steps": args.max_steps,
        "model_size": "small",
        "variant": args.variant,
        "crossnorm_probability": (
            args.crossnorm_probability
            if args.variant == "crossnorm_queue"
            else None
        ),
        "wtconv": (
            {
                "insertion": "student.conv3_postconv_residual",
                "kernel_size": args.wtconv_kernel_size,
                "levels": args.wtconv_levels,
                "wavelet": "db1",
                "residual_scale_initial": 0.0,
            }
            if args.variant == "wtconv_conv3"
            else None
        ),
        "sspcab": (
            {
                "insertion": "student.conv3_replacement",
                "kernel_size": args.sspcab_kernel_size,
                "dilation": args.sspcab_dilation,
                "reduction_ratio": args.sspcab_reduction_ratio,
                "spatial_crop": 1,
                "loss": "mse_prediction_to_input",
                "lambda": args.sspcab_lambda,
            }
            if args.variant == "sspcab_conv3"
            else None
        ),
        "val_split_mode": "from_train",
        "val_split_ratio": args.val_split_ratio,
        "quantile_split": args.quantile_split,
        "precision": "32-true",
        "reported_metric_score_space": "anomalib_postprocessed_clipped_0_1",
        "scores_file_score_space": "raw_pre_postprocessor_pred_score",
        "protocol_note": (
            "70,000 optimization steps. Pilot replication uses a held-out "
            "10% normal split for map quantiles; comparison-ready runs use "
            "80% train / 20% independent calibration and calculate map "
            "quantiles on the training split."
        ),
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
    train_progress = TrainProgress(run_dir / "progress.json", args.max_steps)
    model_classes = {
        "baseline": EfficientAd,
        "crossnorm_queue": EfficientAdCrossNormQueue,
        "wtconv_conv3": EfficientAdWTConvConv3,
        "sspcab_conv3": EfficientAdSSPCABConv3,
    }
    model_class = model_classes[args.variant]
    model_kwargs: dict[str, Any] = {
        "imagenet_dir": args.imagenette_root,
        "model_size": "small",
        "evaluator": evaluator_for(args.category),
        "visualizer": False,
    }
    if args.variant == "crossnorm_queue":
        model_kwargs["crossnorm_probability"] = args.crossnorm_probability
    elif args.variant == "wtconv_conv3":
        model_kwargs.update(
            wtconv_kernel_size=args.wtconv_kernel_size,
            wtconv_levels=args.wtconv_levels,
        )
    elif args.variant == "sspcab_conv3":
        model_kwargs.update(
            sspcab_kernel_size=args.sspcab_kernel_size,
            sspcab_dilation=args.sspcab_dilation,
            sspcab_reduction_ratio=args.sspcab_reduction_ratio,
            sspcab_lambda=args.sspcab_lambda,
        )
    model = model_class(**model_kwargs)
    engine = Engine(
        default_root_dir=run_dir / "lightning",
        accelerator="gpu",
        devices=1,
        precision="32-true",
        max_steps=args.max_steps,
        limit_val_batches=0,
        num_sanity_val_steps=0,
        logger=False,
        # AUPRO uses a CUDA cumsum without a strict deterministic kernel in
        # PyTorch 2.5. Keep deterministic training enabled, but warn instead
        # of aborting after an otherwise successful 70k-step fit.
        deterministic="warn",
        # Anomalib 2.4.2 dynamically subclasses RichProgressBar in max_steps
        # mode, which makes Lightning checkpoints unpicklable.
        enable_progress_bar=False,
        callbacks=[train_progress],
    )

    torch.cuda.reset_peak_memory_stats()
    training_timer = monotonic()
    engine.fit(model=model, datamodule=train_datamodule)
    training_seconds = monotonic() - training_timer

    model.eval()
    quantile_timer = monotonic()
    quantile_loader = (
        train_datamodule.val_dataloader()
        if args.quantile_split == "validation"
        else train_datamodule.train_dataloader()
    )
    quantiles = model.map_norm_quantiles(quantile_loader)
    model.model.quantiles.update(quantiles)
    quantile_seconds = monotonic() - quantile_timer
    checkpoint_path = run_dir / "checkpoints" / "final.ckpt"
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    engine.trainer.callbacks.remove(train_progress)
    engine.trainer.save_checkpoint(checkpoint_path)
    # Capture is needed only during evaluation. Keeping this script-local
    # callback out of the training checkpoint makes the file portable.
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
        test_timer = monotonic()
        metrics = engine.test(
            model=model,
            datamodule=test_datamodule,
            verbose=False,
        )
        test_seconds = monotonic() - test_timer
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

    elapsed_seconds = (datetime.now(timezone.utc) - started_at).total_seconds()
    payload.update(
        {
            "status": "complete",
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "elapsed_seconds": round(elapsed_seconds, 3),
            "training_seconds": round(training_seconds, 3),
            "quantile_seconds": round(quantile_seconds, 3),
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
