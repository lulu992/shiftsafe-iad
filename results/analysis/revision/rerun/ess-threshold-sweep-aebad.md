# Global ESS-Ratio Threshold Sweep

Rebuilt exactly from stored primary mixed-pool results (6 runs). The primary threshold is 0.30; at that value every rebuilt shift row matches the stored compound-gate row. All other gates (alpha = 0.05, weight clip [0.05, 20], k = 5, 0.95 support quantile, 32 PCA components) are unchanged. Values are percentages.

## Calibration ESS ratio by detector and category

| Detector | Category | Shift-runs | Min | Median | Max | >= 0.30 |
|---|---|---:|---:|---:|---:|---:|
| EfficientAD-S | aebad_s | 9 | 0.087 | 1.000 | 1.000 | 66.67 |
| PatchCore | aebad_s | 9 | 0.027 | 1.000 | 1.000 | 66.67 |

## Pooled deterministic route (all 6 runs, target shifts only)

| ESS threshold | Shifts passing ESS | Automatic decisions | Auto coverage | Population FAR | Defect escape |
|---:|---:|---:|---:|---:|---:|
| 0.00 | 18/18 | 356.0 / 5700 | 6.25 | 1.15 | 4.25 |
| 0.05 | 17/18 | 343.0 / 5700 | 6.02 | 1.03 | 4.18 |
| 0.10 | 14/18 | 25.0 / 5700 | 0.44 | 0.06 | 0.24 |
| 0.15 | 12/18 | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| 0.20 | 12/18 | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| 0.25 | 12/18 | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| 0.30 | 12/18 | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| 0.40 | 12/18 | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| 0.50 | 12/18 | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |

## Pooled randomized route (all 6 runs, target shifts only)

| ESS threshold | Shifts passing ESS | Automatic decisions | Auto coverage | Population FAR | Defect escape |
|---:|---:|---:|---:|---:|---:|
| 0.00 | 18/18 | 2550.0 / 5700 | 44.74 | 2.63 | 43.28 |
| 0.05 | 17/18 | 2318.0 / 5700 | 40.67 | 2.36 | 39.02 |
| 0.10 | 14/18 | 1358.0 / 5700 | 23.82 | 0.84 | 23.85 |
| 0.15 | 12/18 | 894.0 / 5700 | 15.68 | 0.66 | 14.61 |
| 0.20 | 12/18 | 894.0 / 5700 | 15.68 | 0.66 | 14.61 |
| 0.25 | 12/18 | 894.0 / 5700 | 15.68 | 0.66 | 14.61 |
| 0.30 | 12/18 | 894.0 / 5700 | 15.68 | 0.66 | 14.61 |
| 0.40 | 12/18 | 894.0 / 5700 | 15.68 | 0.66 | 14.61 |
| 0.50 | 12/18 | 894.0 / 5700 | 15.68 | 0.66 | 14.61 |

Zero false alarms and zero escape at zero automatic coverage denote full review, not a zero-error automatic system.
