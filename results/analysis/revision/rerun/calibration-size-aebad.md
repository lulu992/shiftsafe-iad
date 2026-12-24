# Calibration Size Needed for Finite Weighted Thresholds

Rule checked against the stored thresholds on 24 run-shift rows; disagreements: 0. `n_min` is the smallest calibration set (same weight profile) for which a query's weighted threshold is finite at the primary alpha. Values are medians over runs.

| Detector | Category | Shift | Calib. n | Median n_min | 90th pct n_min | Finite at n=36 | Finite at n=50 | Finite at n=100 | Finite at n=200 | Finite at n=500 | Finite at n=1000 | Finite at n=5000 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| EfficientAD-S | aebad_s | 0 | 104 | 43 | 159 | 44% | 56% | 80% | 94% | 100% | 100% | 100% |
| EfficientAD-S | aebad_s | 1 | 104 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 1% |
| EfficientAD-S | aebad_s | 2 | 104 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| EfficientAD-S | aebad_s | 3 | 104 | 422 | 422 | 18% | 21% | 28% | 39% | 100% | 100% | 100% |
| PatchCore | aebad_s | 0 | 104 | 188 | 403 | 21% | 26% | 37% | 50% | 88% | 100% | 100% |
| PatchCore | aebad_s | 1 | 104 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| PatchCore | aebad_s | 2 | 104 | 7600 | 7600 | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| PatchCore | aebad_s | 3 | 104 | 2254 | 2254 | 3% | 4% | 5% | 6% | 8% | 9% | 100% |
