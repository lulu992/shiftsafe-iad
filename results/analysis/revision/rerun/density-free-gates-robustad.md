# Density-Ratio-Free Review Gates (RobustAD, 30 runs)

30 runs, target shifts only, pooled. Coverage is the share of target images decided automatically; FAR and escape are over all normal and all anomalous target images; escape per automatic decision is missed defects divided by automatic decisions.

## all, deterministic route

| Gate | Automatic decisions | Coverage | FAR | Escape | FAR among automatic normals | Escape among automatic anomalies |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary conformal, no gate | 30700.0 / 30700 | 100.00 | 84.88 | 5.11 | 84.88 | 5.11 |
| Ordinary conformal + kNN-distance gate | 6070.0 / 30700 | 19.77 | 7.58 | 4.16 | 37.37 | 21.82 |
| Ordinary conformal + Mahalanobis gate | 5445.0 / 30700 | 17.74 | 6.60 | 4.09 | 36.33 | 23.91 |
| ShiftSafe (weighted + ESS + support) | 12.0 / 30700 | 0.04 | 0.01 | 0.00 | 28.57 | 0.00 |

## all, randomized route

| Gate | Automatic decisions | Coverage | FAR | Escape | FAR among automatic normals | Escape among automatic anomalies |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary conformal, no gate | 30700.0 / 30700 | 100.00 | 86.48 | 3.87 | 86.48 | 3.87 |
| Ordinary conformal + kNN-distance gate | 6070.0 / 30700 | 19.77 | 8.25 | 3.29 | 40.67 | 17.29 |
| Ordinary conformal + Mahalanobis gate | 5445.0 / 30700 | 17.74 | 7.21 | 3.27 | 39.71 | 19.07 |
| ShiftSafe (weighted + ESS + support) | 2724.0 / 30700 | 8.87 | 0.44 | 7.46 | 4.59 | 93.91 |

## EfficientAD-S, deterministic route

| Gate | Automatic decisions | Coverage | FAR | Escape | FAR among automatic normals | Escape among automatic anomalies |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary conformal, no gate | 15350.0 / 15350 | 100.00 | 93.20 | 2.19 | 93.20 | 2.19 |
| Ordinary conformal + kNN-distance gate | 3015.0 / 15350 | 19.64 | 13.51 | 2.16 | 67.74 | 11.23 |
| Ordinary conformal + Mahalanobis gate | 2395.0 / 15350 | 15.60 | 10.19 | 2.08 | 63.90 | 13.75 |
| ShiftSafe (weighted + ESS + support) | 12.0 / 15350 | 0.08 | 0.02 | 0.00 | 28.57 | 0.00 |

## EfficientAD-S, randomized route

| Gate | Automatic decisions | Coverage | FAR | Escape | FAR among automatic normals | Escape among automatic anomalies |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary conformal, no gate | 15350.0 / 15350 | 100.00 | 93.78 | 1.84 | 93.78 | 1.84 |
| Ordinary conformal + kNN-distance gate | 3015.0 / 15350 | 19.64 | 14.03 | 1.82 | 70.35 | 9.49 |
| Ordinary conformal + Mahalanobis gate | 2395.0 / 15350 | 15.60 | 10.67 | 1.76 | 66.93 | 11.62 |
| ShiftSafe (weighted + ESS + support) | 1520.0 / 15350 | 9.90 | 0.64 | 8.21 | 5.96 | 93.04 |

## PatchCore, deterministic route

| Gate | Automatic decisions | Coverage | FAR | Escape | FAR among automatic normals | Escape among automatic anomalies |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary conformal, no gate | 15350.0 / 15350 | 100.00 | 76.57 | 8.03 | 76.57 | 8.03 |
| Ordinary conformal + kNN-distance gate | 3055.0 / 15350 | 19.90 | 1.64 | 6.16 | 7.98 | 32.58 |
| Ordinary conformal + Mahalanobis gate | 3050.0 / 15350 | 19.87 | 3.01 | 6.11 | 14.77 | 31.93 |
| ShiftSafe (weighted + ESS + support) | 0.0 / 15350 | 0.00 | 0.00 | 0.00 | - | - |

## PatchCore, randomized route

| Gate | Automatic decisions | Coverage | FAR | Escape | FAR among automatic normals | Escape among automatic anomalies |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary conformal, no gate | 15350.0 / 15350 | 100.00 | 79.19 | 5.90 | 79.19 | 5.90 |
| Ordinary conformal + kNN-distance gate | 3055.0 / 15350 | 19.90 | 2.46 | 4.77 | 11.96 | 25.23 |
| Ordinary conformal + Mahalanobis gate | 3050.0 / 15350 | 19.87 | 3.76 | 4.77 | 18.42 | 24.95 |
| ShiftSafe (weighted + ESS + support) | 1204.0 / 15350 | 7.84 | 0.24 | 6.72 | 2.83 | 94.99 |
