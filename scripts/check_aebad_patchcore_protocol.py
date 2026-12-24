#!/usr/bin/env python3
"""Protocol check for the AeBAD-S PatchCore gap (re-review item 9).

The audit trains PatchCore on 80% of the AeBAD-S training images at a
256x256 input without cropping. The AeBAD benchmark paper (Zhang et al.)
reports PatchCore from the official code, whose default preprocessing, like
that of the MMR method in the same paper, resizes to 256x256 and center-crops
to 224x224, and which trains on the whole training set. This script evaluates
one seed under the remaining cells of that 2x2 design (training set: 80% /
100%; preprocessing: 256 / 256->224 crop), with the detector settings of
run_patchcore_baseline.py otherwise unchanged. Only image AUROC is recorded;
no score enters calibration.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import shlex
import sys
from time import monotonic

import torch
from lightning import seed_everything

os.environ.setdefault("TIMM_USE_OLD_CACHE", "1")

from anomalib import __version__ as anomalib_version
from anomalib.engine import Engine
from anomalib.metrics import AUROC, Evaluator
from anomalib.models import Patchcore

from shiftsafe_iad.data import build_anomalib_folder

CONDITIONS = ("same", "background", "illumination", "view")
VARIANTS = {
    # name: (val_split_mode, val_split_ratio, center_crop)
    "split80_256": ("from_train", 0.2, None),
    "full_256": ("none", 0.2, None),
    "split80_256crop224": ("from_train", 0.2, (224, 224)),
    "full_256crop224": ("none", 0.2, (224, 224)),
}
REMOTE_ROOT = os.environ.get("SHIFTSAFE_REMOTE_ROOT", "/workspace").rstrip("/") + "/"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--variants", nargs="+", default=list(VARIANTS), choices=tuple(VARIANTS))
    parser.add_argument("--num-workers", type=int, default=4)
    args = parser.parse_args()
    for path in (args.dataset_root, args.output):
        if not str(path.resolve()).startswith(REMOTE_ROOT):
            raise SystemExit(f"Remote path must stay under {REMOTE_ROOT}: {path}")
    if not torch.cuda.is_available():
        raise SystemExit("CUDA is unavailable.")

    payload = {
        "purpose": "AeBAD-S PatchCore protocol check (training-set size x preprocessing)",
        "command": shlex.join(sys.argv),
        "started_at": datetime.now(timezone.utc).isoformat(),
        "host": platform.node(),
        "gpu": torch.cuda.get_device_name(0),
        "torch": torch.__version__,
        "anomalib": anomalib_version,
        "seed": args.seed,
        "backbone": "wide_resnet50_2.tv_in1k",
        "layers": ["layer2", "layer3"],
        "coreset_sampling_ratio": 0.1,
        "num_neighbors": 9,
        "score_space": "anomalib_postprocessed_clipped_0_1 (image_AUROC)",
        "variants": {},
    }
    if args.output.is_file():
        payload["variants"] = json.loads(args.output.read_text())["variants"]
    for name in args.variants:
        if name in payload["variants"]:
            continue
        mode, ratio, crop = VARIANTS[name]
        seed_everything(args.seed, workers=True)
        kwargs = dict(train_batch_size=1, eval_batch_size=1, num_workers=args.num_workers,
                      seed=args.seed, val_split_mode=mode, val_split_ratio=ratio)
        model = Patchcore(
            backbone="wide_resnet50_2.tv_in1k",
            layers=("layer2", "layer3"),
            pre_trained=True,
            coreset_sampling_ratio=0.1,
            num_neighbors=9,
            precision="float32",
            pre_processor=Patchcore.configure_pre_processor(image_size=(256, 256), center_crop_size=crop),
            evaluator=Evaluator(test_metrics=[AUROC(fields=["pred_score", "gt_label"], prefix="image_")],
                                compute_on_cpu=True),
            visualizer=False,
        )
        engine = Engine(default_root_dir=args.output.parent / f"lightning-{name}", accelerator="gpu",
                        devices=1, max_epochs=1, limit_val_batches=0, num_sanity_val_steps=0,
                        logger=False, deterministic="warn", enable_progress_bar=False)
        train_dm = build_anomalib_folder(args.dataset_root, "aebad_s", 0, **kwargs)
        timer = monotonic()
        engine.fit(model=model, datamodule=train_dm)
        train_dm.setup("fit")
        n_train = len(train_dm.train_data)
        row = {"val_split_mode": mode, "center_crop": crop, "train_images": n_train,
               "train_seconds": round(monotonic() - timer, 1), "image_AUROC": {}}
        for shift, condition in enumerate(CONDITIONS):
            test_dm = build_anomalib_folder(args.dataset_root, "aebad_s", shift, **kwargs)
            metrics = engine.test(model=model, datamodule=test_dm, verbose=False)
            row["image_AUROC"][condition] = round(100 * float(metrics[0]["image_AUROC"]), 2)
        row["image_AUROC"]["mean_changed"] = round(
            sum(row["image_AUROC"][c] for c in CONDITIONS[1:]) / 3, 2)
        payload["variants"][name] = row
        print(name, json.dumps(row), flush=True)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(payload, indent=2) + "\n")
    payload["completed_at"] = datetime.now(timezone.utc).isoformat()
    args.output.write_text(json.dumps(payload, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
