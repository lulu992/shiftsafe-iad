# Calibration Size Needed for Finite Weighted Thresholds

Rule checked against the stored thresholds on 190 run-shift rows; disagreements: 0. `n_min` is the smallest calibration set (same weight profile) for which a query's weighted threshold is finite at the primary alpha. Values are medians over runs.

| Detector | Category | Shift | Calib. n | Median n_min | 90th pct n_min | Finite at n=36 | Finite at n=50 | Finite at n=100 | Finite at n=200 | Finite at n=500 | Finite at n=1000 | Finite at n=5000 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| EfficientAD-S | metal_parts | 0 | 36 | 58 | 301 | 40% | 45% | 59% | 74% | 100% | 100% | 100% |
| EfficientAD-S | metal_parts | 1 | 36 | 622 | 714 | 24% | 26% | 34% | 50% | 67% | 90% | 100% |
| EfficientAD-S | metal_parts | 2 | 36 | 5452 | 5452 | 1% | 1% | 2% | 3% | 4% | 6% | 46% |
| EfficientAD-S | metal_parts | 3 | 36 | 7400 | 7400 | 0% | 0% | 1% | 1% | 2% | 3% | 24% |
| EfficientAD-S | metal_parts | 4 | 36 | 549 | 549 | 8% | 9% | 10% | 12% | 48% | 82% | 100% |
| EfficientAD-S | metal_parts | 5 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| EfficientAD-S | metal_parts | 6 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| EfficientAD-S | pcb | 0 | 36 | 306 | 306 | 20% | 22% | 30% | 38% | 88% | 100% | 100% |
| EfficientAD-S | pcb | 1 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| EfficientAD-S | pcb | 2 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| EfficientAD-S | pcb | 3 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| EfficientAD-S | pcb | 4 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| EfficientAD-S | pcb | 5 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| EfficientAD-S | piled_bags | 0 | 36 | 3827 | 3827 | 0% | 0% | 1% | 1% | 3% | 5% | 63% |
| EfficientAD-S | piled_bags | 1 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| EfficientAD-S | piled_bags | 2 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| EfficientAD-S | piled_bags | 3 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| EfficientAD-S | piled_bags | 4 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| EfficientAD-S | piled_bags | 5 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| PatchCore | metal_parts | 0 | 36 | 57 | 223 | 42% | 48% | 61% | 73% | 100% | 100% | 100% |
| PatchCore | metal_parts | 1 | 36 | 623 | 623 | 13% | 14% | 18% | 20% | 54% | 85% | 100% |
| PatchCore | metal_parts | 2 | 36 | 4136 | 4136 | 0% | 0% | 0% | 1% | 2% | 4% | 63% |
| PatchCore | metal_parts | 3 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 1% | 3% |
| PatchCore | metal_parts | 4 | 36 | 482 | 482 | 8% | 8% | 8% | 9% | 64% | 100% | 100% |
| PatchCore | metal_parts | 5 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| PatchCore | metal_parts | 6 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| PatchCore | pcb | 0 | 36 | 252 | 252 | 15% | 17% | 23% | 56% | 86% | 100% | 100% |
| PatchCore | pcb | 1 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| PatchCore | pcb | 2 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 1% |
| PatchCore | pcb | 3 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| PatchCore | pcb | 4 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| PatchCore | pcb | 5 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| PatchCore | piled_bags | 0 | 36 | 6959 | 6959 | 1% | 1% | 1% | 1% | 1% | 1% | 41% |
| PatchCore | piled_bags | 1 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| PatchCore | piled_bags | 2 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| PatchCore | piled_bags | 3 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| PatchCore | piled_bags | 4 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| PatchCore | piled_bags | 5 | 36 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
