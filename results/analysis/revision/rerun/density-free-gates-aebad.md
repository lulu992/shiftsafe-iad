# Density-Ratio-Free Review Gates (AeBAD-S, 6 runs)

6 runs, target shifts only, pooled. Coverage is the share of target images decided automatically; FAR and escape are over all normal and all anomalous target images; escape per automatic decision is missed defects divided by automatic decisions.

## all, deterministic route

| Gate | Automatic decisions | Coverage | FAR | Escape | FAR among automatic normals | Escape among automatic anomalies |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary conformal, no gate | 5700.0 / 5700 | 100.00 | 61.09 | 28.94 | 61.09 | 28.94 |
| Ordinary conformal + kNN-distance gate | 2550.0 / 5700 | 44.74 | 11.60 | 20.75 | 31.10 | 43.65 |
| Ordinary conformal + Mahalanobis gate | 2994.0 / 5700 | 52.53 | 17.31 | 20.89 | 39.65 | 37.40 |
| ShiftSafe (weighted + ESS + support) | 0.0 / 5700 | 0.00 | 0.00 | 0.00 | - | - |

## all, randomized route

| Gate | Automatic decisions | Coverage | FAR | Escape | FAR among automatic normals | Escape among automatic anomalies |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary conformal, no gate | 5700.0 / 5700 | 100.00 | 62.06 | 27.84 | 62.06 | 27.84 |
| Ordinary conformal + kNN-distance gate | 2550.0 / 5700 | 44.74 | 11.91 | 20.29 | 31.91 | 42.69 |
| Ordinary conformal + Mahalanobis gate | 2994.0 / 5700 | 52.53 | 17.72 | 20.40 | 40.58 | 36.51 |
| ShiftSafe (weighted + ESS + support) | 894.0 / 5700 | 15.68 | 0.66 | 14.61 | 4.02 | 94.65 |

## EfficientAD-S, deterministic route

| Gate | Automatic decisions | Coverage | FAR | Escape | FAR among automatic normals | Escape among automatic anomalies |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary conformal, no gate | 2850.0 / 2850 | 100.00 | 63.33 | 39.86 | 63.33 | 39.86 |
| Ordinary conformal + kNN-distance gate | 1224.0 / 2850 | 42.95 | 7.82 | 30.77 | 19.93 | 69.39 |
| Ordinary conformal + Mahalanobis gate | 999.0 / 2850 | 35.05 | 4.36 | 28.16 | 14.53 | 76.21 |
| ShiftSafe (weighted + ESS + support) | 0.0 / 2850 | 0.00 | 0.00 | 0.00 | - | - |

## EfficientAD-S, randomized route

| Gate | Automatic decisions | Coverage | FAR | Escape | FAR among automatic normals | Escape among automatic anomalies |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary conformal, no gate | 2850.0 / 2850 | 100.00 | 63.63 | 38.78 | 63.63 | 38.78 |
| Ordinary conformal + kNN-distance gate | 1224.0 / 2850 | 42.95 | 7.85 | 30.46 | 20.01 | 68.68 |
| Ordinary conformal + Mahalanobis gate | 999.0 / 2850 | 35.05 | 4.39 | 28.02 | 14.63 | 75.81 |
| ShiftSafe (weighted + ESS + support) | 264.0 / 2850 | 9.26 | 0.44 | 8.75 | 4.82 | 94.31 |

## PatchCore, deterministic route

| Gate | Automatic decisions | Coverage | FAR | Escape | FAR among automatic normals | Escape among automatic anomalies |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary conformal, no gate | 2850.0 / 2850 | 100.00 | 58.85 | 18.02 | 58.85 | 18.02 |
| Ordinary conformal + kNN-distance gate | 1326.0 / 2850 | 46.53 | 15.38 | 10.72 | 43.48 | 21.14 |
| Ordinary conformal + Mahalanobis gate | 1995.0 / 2850 | 70.00 | 30.26 | 13.62 | 52.80 | 18.22 |
| ShiftSafe (weighted + ESS + support) | 0.0 / 2850 | 0.00 | 0.00 | 0.00 | - | - |

## PatchCore, randomized route

| Gate | Automatic decisions | Coverage | FAR | Escape | FAR among automatic normals | Escape among automatic anomalies |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary conformal, no gate | 2850.0 / 2850 | 100.00 | 60.49 | 16.90 | 60.49 | 16.90 |
| Ordinary conformal + kNN-distance gate | 1326.0 / 2850 | 46.53 | 15.96 | 10.12 | 45.11 | 19.96 |
| Ordinary conformal + Mahalanobis gate | 1995.0 / 2850 | 70.00 | 31.04 | 12.78 | 54.17 | 17.09 |
| ShiftSafe (weighted + ESS + support) | 630.0 / 2850 | 22.11 | 0.87 | 20.47 | 3.70 | 94.80 |
