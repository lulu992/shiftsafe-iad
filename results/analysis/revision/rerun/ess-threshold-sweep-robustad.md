# Global ESS-Ratio Threshold Sweep

Rebuilt exactly from stored primary mixed-pool results (30 runs). The primary threshold is 0.30; at that value every rebuilt shift row matches the stored compound-gate row. All other gates (alpha = 0.05, weight clip [0.05, 20], k = 5, 0.95 support quantile, 32 PCA components) are unchanged. Values are percentages.

## Calibration ESS ratio by detector and category

| Detector | Category | Shift-runs | Min | Median | Max | >= 0.30 |
|---|---|---:|---:|---:|---:|---:|
| EfficientAD-S | metal_parts | 30 | 0.054 | 0.522 | 1.000 | 60.00 |
| EfficientAD-S | pcb | 25 | 1.000 | 1.000 | 1.000 | 100.00 |
| EfficientAD-S | piled_bags | 25 | 1.000 | 1.000 | 1.000 | 100.00 |
| PatchCore | metal_parts | 30 | 0.034 | 0.597 | 1.000 | 56.67 |
| PatchCore | pcb | 25 | 1.000 | 1.000 | 1.000 | 100.00 |
| PatchCore | piled_bags | 25 | 1.000 | 1.000 | 1.000 | 100.00 |

## Pooled deterministic route (all 30 runs, target shifts only)

| ESS threshold | Shifts passing ESS | Automatic decisions | Auto coverage | Population FAR | Defect escape |
|---:|---:|---:|---:|---:|---:|
| 0.00 | 160/160 | 519.0 / 30700 | 1.69 | 0.47 | 0.32 |
| 0.05 | 158/160 | 489.0 / 30700 | 1.59 | 0.44 | 0.30 |
| 0.10 | 148/160 | 318.0 / 30700 | 1.04 | 0.22 | 0.21 |
| 0.15 | 146/160 | 225.0 / 30700 | 0.73 | 0.18 | 0.14 |
| 0.20 | 142/160 | 133.0 / 30700 | 0.43 | 0.06 | 0.09 |
| 0.25 | 139/160 | 93.0 / 30700 | 0.30 | 0.06 | 0.06 |
| 0.30 | 135/160 | 12.0 / 30700 | 0.04 | 0.01 | 0.00 |
| 0.40 | 132/160 | 7.0 / 30700 | 0.02 | 0.01 | 0.00 |
| 0.50 | 131/160 | 5.0 / 30700 | 0.02 | 0.00 | 0.00 |

## Pooled randomized route (all 30 runs, target shifts only)

| ESS threshold | Shifts passing ESS | Automatic decisions | Auto coverage | Population FAR | Defect escape |
|---:|---:|---:|---:|---:|---:|
| 0.00 | 160/160 | 6070.0 / 30700 | 19.77 | 1.36 | 16.79 |
| 0.05 | 158/160 | 5840.0 / 30700 | 19.02 | 1.29 | 16.14 |
| 0.10 | 148/160 | 4644.0 / 30700 | 15.13 | 0.84 | 12.75 |
| 0.15 | 146/160 | 4381.0 / 30700 | 14.27 | 0.78 | 12.10 |
| 0.20 | 142/160 | 3741.0 / 30700 | 12.19 | 0.55 | 10.41 |
| 0.25 | 139/160 | 3270.0 / 30700 | 10.65 | 0.55 | 9.10 |
| 0.30 | 135/160 | 2724.0 / 30700 | 8.87 | 0.44 | 7.46 |
| 0.40 | 132/160 | 2149.0 / 30700 | 7.00 | 0.33 | 5.90 |
| 0.50 | 131/160 | 1960.0 / 30700 | 6.38 | 0.28 | 5.39 |

Zero false alarms and zero escape at zero automatic coverage denote full review, not a zero-error automatic system.
