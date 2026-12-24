#!/usr/bin/env python3
"""Train a baseline once and evaluate AeBAD-S conditions."""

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

os.environ.setdefault("TIMM_USE_OLD_CACHE", "1")

from anomalib import __version__ as anomalib_version
from anomalib.engine import Engine
from anomalib.metrics import AUROC, Evaluator
from anomalib.models import EfficientAd, Patchcore

from shiftsafe_iad.data import build_aebad_s_folder, prepare_aebad_s_clean_view


CONDITIONS = ("same", "background", "illumination", "view")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dataset-root",
        type=Path,
        default=Path("/workspace/datasets/AeBAD"),
    )
    parser.add_argument(
        "--imagenette-root",
        type=Path,
        default=Path("/workspace/datasets/imagenette2"),
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path("/workspace/shiftsafe-runs/aebad-s"),
    )
    parser.add_argument(
        "--detector",
        choices=("efficientad_s", "patchcore"),
        required=True,
    )
    parser.add_argument("--conditions", nargs="+", choices=CONDITIONS)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-steps", type=int, default=10_000)
    parser.add_argument("--num-workers", type=int, default=4)
    parser.add_argument("--val-split-ratio", type=float, default=0.2)
    parser.add_argument("--artifact-type", default="external_validation_pilot")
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
    """Capture compact per-image test outputs."""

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

    def __init__(self, path: Path, max_steps: int, interval: int = 500) -> None:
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


def project_tree_sha256() -> str:
    project_root = Path(__file__).resolve().parents[1]
    included_roots = ("configs", "docs", "scripts", "src", "tests")
    files = [
        path
        for root_name in included_roots
        for path in (project_root / root_name).rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    ]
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


def evaluator() -> Evaluator:
    return Evaluator(
        test_metrics=[AUROC(fields=["pred_score", "gt_label"], prefix="image_")],
        compute_on_cpu=True,
    )


def build_model(args: argparse.Namespace):
    if args.detector == "efficientad_s":
        if not (args.imagenette_root / "train").is_dir():
            raise SystemExit("Imagenette training data is incomplete.")
        return EfficientAd(
            imagenet_dir=args.imagenette_root,
            model_size="small",
            evaluator=evaluator(),
            visualizer=False,
        )
    return Patchcore(
        backbone="wide_resnet50_2.tv_in1k",
        layers=("layer2", "layer3"),
        pre_trained=True,
        coreset_sampling_ratio=0.1,
        num_neighbors=9,
        precision="float32",
        evaluator=evaluator(),
        visualizer=False,
    )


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
        raise SystemExit("AeBAD provisioning manifest is missing.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    clean_root = prepare_aebad_s_clean_view(args.dataset_root)
    conditions = list(dict.fromkeys(args.conditions or CONDITIONS))

    seed_everything(args.seed, workers=True)
    torch.set_float32_matmul_precision("highest")
    split_tag = int(round(100 * args.val_split_ratio))
    steps_tag = f"-steps{args.max_steps}" if args.detector == "efficientad_s" else ""
    run_id = f"{args.detector}-aebad-s-seed{args.seed}-v{split_tag}{steps_tag}"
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
        "dataset_id": "aebad_s",
        "dataset_manifest": manifest,
        "dataset_clean_view": str(clean_root),
        "detector": args.detector,
        "conditions": conditions,
        "seed": args.seed,
        "val_split_mode": "from_train",
        "val_split_ratio": args.val_split_ratio,
        "max_steps": args.max_steps if args.detector == "efficientad_s" else None,
        "reported_metric_score_space": "anomalib_postprocessed_clipped_0_1",
        "scores_file_score_space": "raw_pre_postprocessor_pred_score",
        "results": [],
    }
    atomic_json(result_path, payload)

    train_datamodule = build_aebad_s_folder(
        args.dataset_root,
        conditions[0],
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

    callbacks: list[Callback] = []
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
    engine.fit(model=model, datamodule=train_datamodule)
    training_seconds = monotonic() - training_timer

    checkpoint_path = run_dir / "checkpoints" / "final.ckpt"
    if args.detector == "efficientad_s":
        model.eval()
        quantiles = model.map_norm_quantiles(train_datamodule.train_dataloader())
        model.model.quantiles.update(quantiles)
        for callback in callbacks:
            if callback in engine.trainer.callbacks:
                engine.trainer.callbacks.remove(callback)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    engine.trainer.save_checkpoint(checkpoint_path)
    engine.trainer.callbacks.insert(0, score_capture)

    condition_results = []
    for condition in conditions:
        test_datamodule = build_aebad_s_folder(
            args.dataset_root,
            condition,
            include_masks=False,
            train_batch_size=1,
            eval_batch_size=1,
            num_workers=args.num_workers,
            seed=args.seed,
            val_split_mode="from_train",
            val_split_ratio=args.val_split_ratio,
        )
        score_capture.reset()
        test_timer = monotonic()
        metrics = engine.test(model=model, datamodule=test_datamodule, verbose=False)
        test_seconds = monotonic() - test_timer
        score_path = run_dir / "scores" / f"condition-{condition}.jsonl"
        score_path.parent.mkdir(parents=True, exist_ok=True)
        score_path.write_text(
            "".join(json.dumps(row) + "\n" for row in score_capture.rows),
            encoding="utf-8",
        )
        condition_results.append(
            {
                "condition": condition,
                "test_seconds": round(test_seconds, 3),
                "num_images": len(score_capture.rows),
                "metrics": json_value(metrics),
                "scores_file": str(score_path),
            }
        )
        payload["results"] = condition_results
        atomic_json(result_path, payload)

    elapsed_seconds = (datetime.now(timezone.utc) - started_at).total_seconds()
    payload.update(
        {
            "status": "complete",
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "elapsed_seconds": round(elapsed_seconds, 3),
            "training_seconds": round(training_seconds, 3),
            "peak_memory_mib": round(torch.cuda.max_memory_allocated() / 1024**2, 2),
            "checkpoint": str(checkpoint_path),
            "results": condition_results,
        }
    )
    atomic_json(result_path, payload)
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
