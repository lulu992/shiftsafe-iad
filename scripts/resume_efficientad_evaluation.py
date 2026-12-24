#!/usr/bin/env python3
"""Resume EfficientAD shift evaluation from a completed training checkpoint."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from time import monotonic
from typing import Any

import torch
from lightning import Callback, seed_everything

from anomalib.engine import Engine
from anomalib.metrics import AUPRO, AUROC, Evaluator
from anomalib.models import EfficientAd

from shiftsafe_iad.data import build_anomalib_folder, resolve_domain
from shiftsafe_iad.models import (
    EfficientAdCrossNormQueue,
    EfficientAdSSPCABConv3,
    EfficientAdWTConvConv3,
)


SHIFT_COUNTS = {"metal_parts": 7, "pcb": 6, "piled_bags": 6}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path)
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
    parser.add_argument("--shifts", nargs="+", type=int)
    parser.add_argument("--num-workers", type=int, default=4)
    parser.add_argument("--force", action="store_true")
    return parser.parse_args()


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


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


def tensor_list(value: Any) -> list[Any]:
    if isinstance(value, torch.Tensor):
        return value.detach().cpu().reshape(-1).tolist()
    if isinstance(value, (list, tuple)):
        return list(value)
    return [value]


class ImageScoreCapture(Callback):
    """Capture compact per-image test outputs and load legacy checkpoints."""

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


class TrainProgress:
    """Compatibility shim for checkpoints that serialized the progress callback."""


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


def validate_remote_path(path: Path, name: str) -> Path:
    resolved = path.resolve()
    if not str(resolved).startswith("/workspace/"):
        raise SystemExit(f"{name} must stay under /workspace: {resolved}")
    return resolved


def main() -> int:
    args = parse_args()
    run_dir = validate_remote_path(args.run_dir, "--run-dir")
    dataset_root = validate_remote_path(args.dataset_root, "--dataset-root")
    imagenette_root = validate_remote_path(args.imagenette_root, "--imagenette-root")
    result_path = run_dir / "result.json"
    if not result_path.is_file():
        raise SystemExit(f"Missing result manifest: {result_path}")
    payload = json.loads(result_path.read_text(encoding="utf-8"))
    category = str(payload["category"])
    if category not in SHIFT_COUNTS:
        raise SystemExit(f"Unsupported category in manifest: {category}")
    seed = int(payload["seed"])
    val_split_ratio = float(payload.get("val_split_ratio", 0.1))
    variant = str(payload.get("variant", "baseline"))
    if variant not in {
        "baseline",
        "crossnorm_queue",
        "wtconv_conv3",
        "sspcab_conv3",
    }:
        raise SystemExit(f"Unsupported variant in manifest: {variant}")

    checkpoint = args.checkpoint or run_dir / "checkpoints" / "final.ckpt"
    checkpoint = validate_remote_path(checkpoint, "--checkpoint")
    if not checkpoint.is_file():
        raise SystemExit(f"Missing completed checkpoint: {checkpoint}")
    if not torch.cuda.is_available():
        raise SystemExit("CUDA is unavailable.")

    requested = args.shifts or list(range(SHIFT_COUNTS[category]))
    invalid = [shift for shift in requested if not 0 <= shift < SHIFT_COUNTS[category]]
    if invalid:
        raise SystemExit(f"Invalid shifts for {category}: {invalid}")
    completed = {int(item["shift"]) for item in payload.get("results", [])}
    shifts = requested if args.force else [s for s in requested if s not in completed]

    seed_everything(seed, workers=True)
    torch.set_float32_matmul_precision("highest")
    score_capture = ImageScoreCapture()
    model_classes = {
        "baseline": EfficientAd,
        "crossnorm_queue": EfficientAdCrossNormQueue,
        "wtconv_conv3": EfficientAdWTConvConv3,
        "sspcab_conv3": EfficientAdSSPCABConv3,
    }
    model_class = model_classes[variant]
    model_kwargs: dict[str, Any] = {
        "imagenet_dir": imagenette_root,
        "model_size": "small",
        "evaluator": evaluator_for(category),
        "visualizer": False,
    }
    if variant == "crossnorm_queue":
        model_kwargs["crossnorm_probability"] = float(
            payload.get("crossnorm_probability", 0.5)
        )
    elif variant == "wtconv_conv3":
        wtconv = payload.get("wtconv") or {}
        model_kwargs.update(
            wtconv_kernel_size=int(wtconv.get("kernel_size", 5)),
            wtconv_levels=int(wtconv.get("levels", 1)),
        )
    elif variant == "sspcab_conv3":
        sspcab = payload.get("sspcab") or {}
        model_kwargs.update(
            sspcab_kernel_size=int(sspcab.get("kernel_size", 1)),
            sspcab_dilation=int(sspcab.get("dilation", 1)),
            sspcab_reduction_ratio=int(sspcab.get("reduction_ratio", 8)),
            sspcab_lambda=float(sspcab.get("lambda", 0.1)),
        )
    model = model_class(**model_kwargs)
    engine = Engine(
        default_root_dir=run_dir / "lightning-resume",
        accelerator="gpu",
        devices=1,
        precision="32-true",
        logger=False,
        deterministic="warn",
        enable_progress_bar=False,
        callbacks=[score_capture],
    )

    results_by_shift = {
        int(item["shift"]): item for item in payload.get("results", [])
    }
    resumed_at = datetime.now(timezone.utc)
    payload.update(
        {
            "status": "evaluating_from_checkpoint",
            "resume_checkpoint": str(checkpoint),
            "evaluation_resumed_at": resumed_at.isoformat(),
        }
    )
    atomic_json(result_path, payload)

    for shift in shifts:
        datamodule = build_anomalib_folder(
            dataset_root,
            category,
            shift,
            train_batch_size=1,
            eval_batch_size=1,
            num_workers=args.num_workers,
            seed=seed,
            val_split_mode="from_train",
            val_split_ratio=val_split_ratio,
        )
        score_capture.reset()
        timer = monotonic()
        metrics = engine.test(
            model=model,
            datamodule=datamodule,
            ckpt_path=str(checkpoint),
            verbose=False,
        )
        score_path = run_dir / "scores" / f"shift-{shift}.jsonl"
        score_path.parent.mkdir(parents=True, exist_ok=True)
        score_path.write_text(
            "".join(json.dumps(row) + "\n" for row in score_capture.rows),
            encoding="utf-8",
        )
        results_by_shift[shift] = {
            "shift": shift,
            "test_seconds": round(monotonic() - timer, 3),
            "num_images": len(score_capture.rows),
            "metrics": json_value(metrics),
            "scores_file": str(score_path),
            "resumed_from_checkpoint": True,
        }
        payload["results"] = [
            results_by_shift[key] for key in sorted(results_by_shift)
        ]
        atomic_json(result_path, payload)

    payload.update(
        {
            "status": "complete",
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "checkpoint": str(checkpoint),
            "evaluation_resume_seconds": round(
                (datetime.now(timezone.utc) - resumed_at).total_seconds(), 3
            ),
            "results": [results_by_shift[key] for key in sorted(results_by_shift)],
        }
    )
    atomic_json(result_path, payload)
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
