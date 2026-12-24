#!/usr/bin/env python3
"""Verify that a trained WTConv checkpoint contains an active residual branch."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch


class TrainProgress:
    """Compatibility shim for checkpoints that serialized the progress callback."""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    checkpoint = args.checkpoint.resolve()
    if not str(checkpoint).startswith("/workspace/"):
        raise SystemExit("--checkpoint must stay under /workspace.")
    payload = torch.load(checkpoint, map_location="cpu", weights_only=False)
    state = payload["state_dict"]
    scale_keys = [key for key in state if key.endswith("conv3.residual_scale")]
    if len(scale_keys) != 1:
        raise RuntimeError(f"Expected one residual scale, found {scale_keys}")
    branch_keys = [
        key
        for key in state
        if ".student.conv3.wavelet." in key
        and not key.endswith(("decomposition_filter", "reconstruction_filter"))
    ]
    scale = float(state[scale_keys[0]].item())
    result = {
        "artifact_type": "wtconv_checkpoint_audit",
        "status": "complete",
        "checkpoint": str(checkpoint),
        "global_step": int(payload.get("global_step", -1)),
        "residual_scale_key": scale_keys[0],
        "residual_scale": scale,
        "residual_branch_active": abs(scale) > 1e-12,
        "wavelet_state_tensor_count": len(branch_keys),
        "wavelet_state_l2": float(
            sum(torch.sum(state[key].float() ** 2) for key in branch_keys).sqrt()
        ),
    }
    text = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
