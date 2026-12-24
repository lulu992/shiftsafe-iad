#!/usr/bin/env python3
"""Export compact EfficientAD scores and teacher-domain features from a run."""

from __future__ import annotations

import argparse
from collections import deque
import hashlib
import json
import os
from pathlib import Path
from typing import Any

import numpy as np
import torch
from lightning import Callback, seed_everything

from anomalib.data import Folder
from anomalib.engine import Engine
from anomalib.models import EfficientAd

from shiftsafe_iad.data import build_anomalib_folder, resolve_domain
from shiftsafe_iad.models import (
    EfficientAdCrossNormQueue,
    EfficientAdSSPCABConv3,
    EfficientAdWTConvConv3,
)


REMOTE_ROOT = os.environ.get("SHIFTSAFE_REMOTE_ROOT", "/workspace").rstrip("/") + "/"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, required=True)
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
    parser.add_argument("--num-workers", type=int, default=4)
    return parser.parse_args()


def tensor_list(value: Any) -> list[Any]:
    if isinstance(value, torch.Tensor):
        return value.detach().cpu().reshape(-1).tolist()
    if isinstance(value, (list, tuple)):
        return list(value)
    return [value]


class ScoreFeatureCapture(Callback):
    """Capture raw image scores and pooled teacher features during prediction."""

    def __init__(self, teacher: torch.nn.Module) -> None:
        self.paths: list[str] = []
        self.labels: list[int] = []
        self.scores: list[float] = []
        self.features: list[np.ndarray] = []
        self._feature_batches: deque[torch.Tensor] = deque()
        self._hook = teacher.register_forward_hook(self._capture_teacher)

    def _capture_teacher(
        self,
        module: torch.nn.Module,
        inputs: tuple[torch.Tensor, ...],
        output: torch.Tensor,
    ) -> None:
        del module, inputs
        spatial_mean = output.mean(dim=(-2, -1))
        spatial_std = output.std(dim=(-2, -1), unbiased=False)
        self._feature_batches.append(
            torch.cat((spatial_mean, spatial_std), dim=1).detach().cpu()
        )

    def reset(self) -> None:
        self.paths = []
        self.labels = []
        self.scores = []
        self.features = []
        self._feature_batches.clear()

    def on_predict_batch_end(
        self,
        trainer: Any,
        pl_module: Any,
        outputs: Any,
        batch: Any,
        batch_idx: int,
        dataloader_idx: int = 0,
    ) -> None:
        del trainer, pl_module, batch, batch_idx, dataloader_idx
        if not self._feature_batches:
            raise RuntimeError("Teacher feature hook did not observe a forward pass.")
        feature_batch = self._feature_batches.popleft()
        paths = [str(path) for path in tensor_list(outputs.image_path)]
        labels = [int(label) for label in tensor_list(outputs.gt_label)]
        scores = [float(score) for score in tensor_list(outputs.pred_score)]
        if not (len(paths) == len(labels) == len(scores) == len(feature_batch)):
            raise RuntimeError("Mismatched prediction and feature batch lengths.")
        self.paths.extend(paths)
        self.labels.extend(labels)
        self.scores.extend(scores)
        self.features.extend(feature.numpy() for feature in feature_batch)

    def arrays(self) -> dict[str, np.ndarray]:
        if self._feature_batches:
            raise RuntimeError("Unconsumed teacher feature batches remain.")
        return {
            "image_path": np.asarray(self.paths, dtype=np.str_),
            "gt_label": np.asarray(self.labels, dtype=np.int8),
            "pred_score": np.asarray(self.scores, dtype=np.float32),
            "feature": np.asarray(self.features, dtype=np.float32),
        }

    def close(self) -> None:
        self._hook.remove()


class ImageScoreCapture(Callback):
    """Compatibility shim for pilot checkpoints saved before callback cleanup."""


class TrainProgress:
    """Compatibility shim for checkpoints that serialized the progress callback."""


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def save_capture(path: Path, capture: ScoreFeatureCapture) -> dict[str, Any]:
    arrays = capture.arrays()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("wb") as handle:
        np.savez_compressed(handle, **arrays)
    temporary.replace(path)
    return {
        "path": str(path),
        "sha256": sha256(path),
        "num_images": int(len(arrays["gt_label"])),
        "feature_dim": int(arrays["feature"].shape[1]),
        "normal": int((arrays["gt_label"] == 0).sum()),
        "anomalous": int((arrays["gt_label"] == 1).sum()),
    }


def source_all_loader(
    dataset_root: Path,
    category: str,
    num_workers: int,
    seed: int,
):
    domain = resolve_domain(dataset_root, category, 0)
    datamodule = Folder(
        name=f"robustad_{category}_source_all",
        normal_dir=domain.train_normal,
        normal_test_dir=domain.train_normal,
        train_batch_size=1,
        eval_batch_size=1,
        num_workers=num_workers,
        test_split_mode="from_dir",
        val_split_mode="none",
        seed=seed,
    )
    datamodule.setup("test")
    return datamodule.test_dataloader()


def main() -> int:
    args = parse_args()
    result_path = args.run_dir / "result.json"
    run = json.loads(result_path.read_text(encoding="utf-8"))
    if run.get("status") != "complete":
        raise SystemExit(f"Run is not complete: {result_path}")
    for path in (args.run_dir, args.dataset_root, args.imagenette_root):
        if not str(path.resolve()).startswith(REMOTE_ROOT):
            raise SystemExit(f"Remote path must stay under {REMOTE_ROOT}: {path}")

    category = str(run["category"])
    seed = int(run["seed"])
    val_split_ratio = float(run["val_split_ratio"])
    shifts = [int(shift) for shift in run["shifts"]]
    checkpoint_path = Path(run["checkpoint"])
    seed_everything(seed, workers=True)

    variant = str(run.get("variant", "baseline"))
    model_classes = {
        "baseline": EfficientAd,
        "crossnorm_queue": EfficientAdCrossNormQueue,
        "wtconv_conv3": EfficientAdWTConvConv3,
        "sspcab_conv3": EfficientAdSSPCABConv3,
    }
    if variant not in model_classes:
        raise RuntimeError(f"Unsupported EfficientAD variant: {variant}")
    model_kwargs: dict[str, Any] = {
        "imagenet_dir": args.imagenette_root,
        "model_size": "small",
        "evaluator": False,
        "visualizer": False,
    }
    if variant == "crossnorm_queue":
        model_kwargs["crossnorm_probability"] = float(
            run.get("crossnorm_probability", 0.5)
        )
    elif variant == "wtconv_conv3":
        wtconv = run.get("wtconv") or {}
        model_kwargs.update(
            wtconv_kernel_size=int(wtconv.get("kernel_size", 5)),
            wtconv_levels=int(wtconv.get("levels", 1)),
        )
    elif variant == "sspcab_conv3":
        sspcab = run.get("sspcab") or {}
        model_kwargs.update(
            sspcab_kernel_size=int(sspcab.get("kernel_size", 1)),
            sspcab_dilation=int(sspcab.get("dilation", 1)),
            sspcab_reduction_ratio=int(sspcab.get("reduction_ratio", 8)),
            sspcab_lambda=float(sspcab.get("lambda", 0.1)),
        )
    model = model_classes[variant](**model_kwargs)
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
    incompatible = model.load_state_dict(checkpoint["state_dict"], strict=False)
    disallowed = [
        name
        for name in (*incompatible.missing_keys, *incompatible.unexpected_keys)
        if not name.startswith(("post_processor.", "evaluator."))
    ]
    if disallowed:
        raise RuntimeError(f"Unexpected checkpoint incompatibilities: {disallowed}")
    # Keep EfficientAD's internal map quantiles but avoid target-dependent
    # post-processing while exporting calibration scores.
    model.post_processor = None
    if not model.model.is_set(model.model.quantiles):
        raise RuntimeError("Checkpoint does not contain EfficientAD map quantiles.")

    capture = ScoreFeatureCapture(model.model.teacher)
    engine = Engine(
        default_root_dir=args.run_dir / "embedding-export",
        accelerator="gpu",
        devices=1,
        logger=False,
        enable_progress_bar=False,
        callbacks=[capture],
    )
    export_root = args.run_dir / "embeddings"
    manifest: dict[str, Any] = {
        "run_id": run["run_id"],
        "checkpoint": str(checkpoint_path),
        "category": category,
        "seed": seed,
        "feature": "teacher_spatial_mean_and_std",
        "score_space": "raw_pre_postprocessor_pred_score",
        "score_space_note": (
            "Captured before Anomalib source-range normalization and [0,1] "
            "clipping; intended for calibration and risk-coverage analysis."
        ),
        "files": {},
    }

    train_datamodule = build_anomalib_folder(
        args.dataset_root,
        category,
        shifts[0],
        train_batch_size=1,
        eval_batch_size=1,
        num_workers=args.num_workers,
        seed=seed,
        val_split_mode="from_train",
        val_split_ratio=val_split_ratio,
    )
    train_datamodule.setup("fit")

    capture.reset()
    engine.predict(
        model=model,
        dataloaders=train_datamodule.val_dataloader(),
        return_predictions=False,
    )
    manifest["files"]["source_calibration"] = save_capture(
        export_root / "source-calibration.npz",
        capture,
    )

    capture.reset()
    engine.predict(
        model=model,
        dataloaders=source_all_loader(
            args.dataset_root,
            category,
            args.num_workers,
            seed,
        ),
        return_predictions=False,
    )
    manifest["files"]["source_all"] = save_capture(
        export_root / "source-all.npz",
        capture,
    )

    for shift in shifts:
        target_datamodule = build_anomalib_folder(
            args.dataset_root,
            category,
            shift,
            train_batch_size=1,
            eval_batch_size=1,
            num_workers=args.num_workers,
            seed=seed,
            val_split_mode="from_train",
            val_split_ratio=val_split_ratio,
        )
        target_datamodule.setup("test")
        capture.reset()
        engine.predict(
            model=model,
            dataloaders=target_datamodule.test_dataloader(),
            return_predictions=False,
        )
        manifest["files"][f"shift_{shift}"] = save_capture(
            export_root / f"shift-{shift}.npz",
            capture,
        )

    capture.close()
    manifest_path = export_root / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
