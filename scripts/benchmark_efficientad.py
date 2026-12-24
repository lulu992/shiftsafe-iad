"""Benchmark EfficientAD-S training compute without downloading a dataset."""

from __future__ import annotations

import argparse
import json
import time
from contextlib import nullcontext
from pathlib import Path

import torch
from anomalib.models.image.efficient_ad.torch_model import EfficientAdModel


def train_benchmark(amp: bool, warmup: int, steps: int) -> dict[str, float | str]:
    torch.manual_seed(17)
    device = torch.device("cuda")
    model = EfficientAdModel().to(device)
    model.teacher.requires_grad_(False)
    model.train()
    model.teacher.eval()
    optimizer = torch.optim.Adam(
        [parameter for parameter in model.parameters() if parameter.requires_grad],
        lr=1e-4,
    )
    image = torch.rand(1, 3, 256, 256, device=device)
    imagenet_image = torch.rand_like(image)

    def step() -> float:
        optimizer.zero_grad(set_to_none=True)
        context = torch.autocast("cuda", dtype=torch.float16) if amp else nullcontext()
        with context:
            losses = model(image, batch_imagenet=imagenet_image)
            loss = sum(losses)
        loss.backward()
        optimizer.step()
        return float(loss.detach())

    for _ in range(warmup):
        step()
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()

    started = time.perf_counter()
    final_loss = 0.0
    for _ in range(steps):
        final_loss = step()
    torch.cuda.synchronize()
    elapsed = time.perf_counter() - started

    return {
        "precision": "amp_fp16" if amp else "fp32",
        "steps": steps,
        "elapsed_seconds": round(elapsed, 6),
        "milliseconds_per_step": round(1000.0 * elapsed / steps, 3),
        "steps_per_second": round(steps / elapsed, 3),
        "peak_memory_mib": round(torch.cuda.max_memory_allocated() / 2**20, 2),
        "final_loss": round(final_loss, 6),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--warmup", type=int, default=3)
    parser.add_argument("--steps", type=int, default=10)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is required for this benchmark")

    torch.backends.cudnn.benchmark = True
    results: dict[str, object] = {
        "gpu": torch.cuda.get_device_name(0),
        "torch": torch.__version__,
        "cuda": torch.version.cuda,
        "input_shape": [1, 3, 256, 256],
        "note": "Synthetic compute benchmark; real data-loader timing is measured separately.",
    }
    fp32 = train_benchmark(False, args.warmup, args.steps)
    results["fp32"] = fp32
    try:
        amp = train_benchmark(True, args.warmup, args.steps)
    except Exception as exc:  # Keep the valid FP32 measurement when AMP is unsupported.
        results["amp_fp16"] = {"error": f"{type(exc).__name__}: {exc}"}
    else:
        results["amp_fp16"] = amp
        results["amp_speedup"] = round(
            float(fp32["milliseconds_per_step"]) / float(amp["milliseconds_per_step"]),
            3,
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
