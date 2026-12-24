# Efficiency endpoints per detector run

| Benchmark | Detector | Runs | GPU | Training min (median, range) | Evaluation min (median) | Wall-clock min (median) | Peak GPU memory GiB (max) | GPU-hours total | Runs sharing a GPU |
|---|---|---:|---|---|---:|---:|---:|---:|---:|
| AeBAD-S | EfficientAD-S | 3 | NVIDIA A100-SXM4-80GB | 129.2 (128.6–129.5) | 2.4 | 134.0 | 1.69 | 6.7 | 3 (max 8) |
| AeBAD-S | PatchCore | 3 | NVIDIA L40S | 2.2 (2.2–2.3) | 3.8 | 6.0 | 4.98 | 0.3 | 2 (max 2) |
| RobustAD | EfficientAD-S | 15 | NVIDIA A100-SXM4-40GB, NVIDIA A100-SXM4-80GB | 134.5 (84.3–243.7) | 1.2 | 136.1 | 0.97 | 37.3 | 13 (max 8) |
| RobustAD | PatchCore | 15 | NVIDIA L40S | 0.3 (0.3–0.4) | 1.9 | 2.2 | 1.78 | 0.5 | 12 (max 2) |
