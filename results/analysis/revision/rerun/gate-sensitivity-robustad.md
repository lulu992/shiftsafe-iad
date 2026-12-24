# Gate Sensitivity and Risk-Coverage Frontier (RobustAD, 30 runs)

30 runs, target shifts only, pooled over runs. Each row changes one parameter from the primary configuration (alpha 0.05, ESS 0.30, support quantile 0.95, k 5, 32 PCA components, weight clip [0.05, 20]). Rates are percentages of all target images (coverage), all normal images (FAR) and all anomalous images (escape).

## One factor at a time: all, deterministic route

| Factor | Configuration | Automatic decisions | Coverage | FAR | Escape |
|---|---|---:|---:|---:|---:|
| neighbors k | neighbors=3 | 12.0 / 30700 | 0.04 | 0.01 | 0.00 |
| neighbors k | primary | 12.0 / 30700 | 0.04 | 0.01 | 0.00 |
| neighbors k | neighbors=10 | 12.0 / 30700 | 0.04 | 0.01 | 0.00 |
| neighbors k | neighbors=20 | 12.0 / 30700 | 0.04 | 0.01 | 0.00 |
| support quantile | support_quantile=0.9 | 12.0 / 30700 | 0.04 | 0.01 | 0.00 |
| support quantile | primary | 12.0 / 30700 | 0.04 | 0.01 | 0.00 |
| support quantile | support_quantile=0.99 | 12.0 / 30700 | 0.04 | 0.01 | 0.00 |
| PCA components | pca_components=8 | 817.0 / 30700 | 2.66 | 0.36 | 0.98 |
| PCA components | pca_components=16 | 182.0 / 30700 | 0.59 | 0.07 | 0.17 |
| PCA components | primary | 12.0 / 30700 | 0.04 | 0.01 | 0.00 |
| PCA components | pca_components=64 | 12.0 / 30700 | 0.04 | 0.01 | 0.00 |
| weight-clip upper bound | weight_clip=[0.05, 5.0] | 60.0 / 30700 | 0.20 | 0.07 | 0.02 |
| weight-clip upper bound | weight_clip=[0.05, 10.0] | 12.0 / 30700 | 0.04 | 0.01 | 0.00 |
| weight-clip upper bound | primary | 12.0 / 30700 | 0.04 | 0.01 | 0.00 |
| weight-clip upper bound | weight_clip=[0.05, 50.0] | 12.0 / 30700 | 0.04 | 0.01 | 0.00 |
| alpha | alpha=0.01 | 0.0 / 30700 | 0.00 | 0.00 | 0.00 |
| alpha | alpha=0.025 | 0.0 / 30700 | 0.00 | 0.00 | 0.00 |
| alpha | primary | 12.0 / 30700 | 0.04 | 0.01 | 0.00 |
| alpha | alpha=0.1 | 15.0 / 30700 | 0.05 | 0.03 | 0.00 |
| alpha | alpha=0.2 | 29.0 / 30700 | 0.09 | 0.07 | 0.00 |

## One factor at a time: all, randomized route

| Factor | Configuration | Automatic decisions | Coverage | FAR | Escape |
|---|---|---:|---:|---:|---:|
| neighbors k | neighbors=3 | 2715.0 / 30700 | 8.84 | 0.44 | 7.32 |
| neighbors k | primary | 2724.0 / 30700 | 8.87 | 0.44 | 7.46 |
| neighbors k | neighbors=10 | 2725.0 / 30700 | 8.88 | 0.44 | 7.47 |
| neighbors k | neighbors=20 | 2763.0 / 30700 | 9.00 | 0.44 | 7.64 |
| support quantile | support_quantile=0.9 | 2561.0 / 30700 | 8.34 | 0.42 | 6.77 |
| support quantile | primary | 2724.0 / 30700 | 8.87 | 0.44 | 7.46 |
| support quantile | support_quantile=0.99 | 3030.0 / 30700 | 9.87 | 0.48 | 8.74 |
| PCA components | pca_components=8 | 4581.0 / 30700 | 14.92 | 1.16 | 12.62 |
| PCA components | pca_components=16 | 2553.0 / 30700 | 8.32 | 0.43 | 6.96 |
| PCA components | primary | 2724.0 / 30700 | 8.87 | 0.44 | 7.46 |
| PCA components | pca_components=64 | 3417.0 / 30700 | 11.13 | 0.52 | 9.41 |
| weight-clip upper bound | weight_clip=[0.05, 5.0] | 2850.0 / 30700 | 9.28 | 0.56 | 7.58 |
| weight-clip upper bound | weight_clip=[0.05, 10.0] | 2724.0 / 30700 | 8.87 | 0.42 | 7.43 |
| weight-clip upper bound | primary | 2724.0 / 30700 | 8.87 | 0.44 | 7.46 |
| weight-clip upper bound | weight_clip=[0.05, 50.0] | 2724.0 / 30700 | 8.87 | 0.47 | 7.48 |
| alpha | alpha=0.01 | 2724.0 / 30700 | 8.87 | 0.07 | 7.84 |
| alpha | alpha=0.025 | 2724.0 / 30700 | 8.87 | 0.19 | 7.69 |
| alpha | primary | 2724.0 / 30700 | 8.87 | 0.44 | 7.46 |
| alpha | alpha=0.1 | 2724.0 / 30700 | 8.87 | 0.96 | 7.01 |
| alpha | alpha=0.2 | 2724.0 / 30700 | 8.87 | 2.02 | 6.12 |

## One factor at a time: EfficientAD-S, deterministic route

| Factor | Configuration | Automatic decisions | Coverage | FAR | Escape |
|---|---|---:|---:|---:|---:|
| neighbors k | neighbors=3 | 12.0 / 15350 | 0.08 | 0.02 | 0.00 |
| neighbors k | primary | 12.0 / 15350 | 0.08 | 0.02 | 0.00 |
| neighbors k | neighbors=10 | 12.0 / 15350 | 0.08 | 0.02 | 0.00 |
| neighbors k | neighbors=20 | 12.0 / 15350 | 0.08 | 0.02 | 0.00 |
| support quantile | support_quantile=0.9 | 12.0 / 15350 | 0.08 | 0.02 | 0.00 |
| support quantile | primary | 12.0 / 15350 | 0.08 | 0.02 | 0.00 |
| support quantile | support_quantile=0.99 | 12.0 / 15350 | 0.08 | 0.02 | 0.00 |
| PCA components | pca_components=8 | 587.0 / 15350 | 3.82 | 0.63 | 1.31 |
| PCA components | pca_components=16 | 158.0 / 15350 | 1.03 | 0.14 | 0.33 |
| PCA components | primary | 12.0 / 15350 | 0.08 | 0.02 | 0.00 |
| PCA components | pca_components=64 | 12.0 / 15350 | 0.08 | 0.01 | 0.00 |
| weight-clip upper bound | weight_clip=[0.05, 5.0] | 60.0 / 15350 | 0.39 | 0.14 | 0.03 |
| weight-clip upper bound | weight_clip=[0.05, 10.0] | 12.0 / 15350 | 0.08 | 0.02 | 0.00 |
| weight-clip upper bound | primary | 12.0 / 15350 | 0.08 | 0.02 | 0.00 |
| weight-clip upper bound | weight_clip=[0.05, 50.0] | 12.0 / 15350 | 0.08 | 0.02 | 0.00 |
| alpha | alpha=0.01 | 0.0 / 15350 | 0.00 | 0.00 | 0.00 |
| alpha | alpha=0.025 | 0.0 / 15350 | 0.00 | 0.00 | 0.00 |
| alpha | primary | 12.0 / 15350 | 0.08 | 0.02 | 0.00 |
| alpha | alpha=0.1 | 15.0 / 15350 | 0.10 | 0.06 | 0.00 |
| alpha | alpha=0.2 | 29.0 / 15350 | 0.19 | 0.13 | 0.00 |

## One factor at a time: EfficientAD-S, randomized route

| Factor | Configuration | Automatic decisions | Coverage | FAR | Escape |
|---|---|---:|---:|---:|---:|
| neighbors k | neighbors=3 | 1516.0 / 15350 | 9.88 | 0.64 | 8.15 |
| neighbors k | primary | 1520.0 / 15350 | 9.90 | 0.64 | 8.21 |
| neighbors k | neighbors=10 | 1516.0 / 15350 | 9.88 | 0.64 | 8.15 |
| neighbors k | neighbors=20 | 1520.0 / 15350 | 9.90 | 0.64 | 8.21 |
| support quantile | support_quantile=0.9 | 1464.0 / 15350 | 9.54 | 0.62 | 7.68 |
| support quantile | primary | 1520.0 / 15350 | 9.90 | 0.64 | 8.21 |
| support quantile | support_quantile=0.99 | 1585.0 / 15350 | 10.33 | 0.64 | 9.10 |
| PCA components | pca_components=8 | 2046.0 / 15350 | 13.33 | 1.73 | 8.77 |
| PCA components | pca_components=16 | 1548.0 / 15350 | 10.08 | 0.66 | 8.32 |
| PCA components | primary | 1520.0 / 15350 | 9.90 | 0.64 | 8.21 |
| PCA components | pca_components=64 | 1960.0 / 15350 | 12.77 | 0.77 | 10.71 |
| weight-clip upper bound | weight_clip=[0.05, 5.0] | 1646.0 / 15350 | 10.72 | 0.98 | 8.50 |
| weight-clip upper bound | weight_clip=[0.05, 10.0] | 1520.0 / 15350 | 9.90 | 0.67 | 8.16 |
| weight-clip upper bound | primary | 1520.0 / 15350 | 9.90 | 0.64 | 8.21 |
| weight-clip upper bound | weight_clip=[0.05, 50.0] | 1520.0 / 15350 | 9.90 | 0.61 | 8.23 |
| alpha | alpha=0.01 | 1520.0 / 15350 | 9.90 | 0.12 | 8.68 |
| alpha | alpha=0.025 | 1520.0 / 15350 | 9.90 | 0.31 | 8.49 |
| alpha | primary | 1520.0 / 15350 | 9.90 | 0.64 | 8.21 |
| alpha | alpha=0.1 | 1520.0 / 15350 | 9.90 | 1.26 | 7.69 |
| alpha | alpha=0.2 | 1520.0 / 15350 | 9.90 | 2.49 | 6.69 |

## One factor at a time: PatchCore, deterministic route

| Factor | Configuration | Automatic decisions | Coverage | FAR | Escape |
|---|---|---:|---:|---:|---:|
| neighbors k | neighbors=3 | 0.0 / 15350 | 0.00 | 0.00 | 0.00 |
| neighbors k | primary | 0.0 / 15350 | 0.00 | 0.00 | 0.00 |
| neighbors k | neighbors=10 | 0.0 / 15350 | 0.00 | 0.00 | 0.00 |
| neighbors k | neighbors=20 | 0.0 / 15350 | 0.00 | 0.00 | 0.00 |
| support quantile | support_quantile=0.9 | 0.0 / 15350 | 0.00 | 0.00 | 0.00 |
| support quantile | primary | 0.0 / 15350 | 0.00 | 0.00 | 0.00 |
| support quantile | support_quantile=0.99 | 0.0 / 15350 | 0.00 | 0.00 | 0.00 |
| PCA components | pca_components=8 | 230.0 / 15350 | 1.50 | 0.08 | 0.65 |
| PCA components | pca_components=16 | 24.0 / 15350 | 0.16 | 0.00 | 0.02 |
| PCA components | primary | 0.0 / 15350 | 0.00 | 0.00 | 0.00 |
| PCA components | pca_components=64 | 0.0 / 15350 | 0.00 | 0.00 | 0.00 |
| weight-clip upper bound | weight_clip=[0.05, 5.0] | 0.0 / 15350 | 0.00 | 0.00 | 0.00 |
| weight-clip upper bound | weight_clip=[0.05, 10.0] | 0.0 / 15350 | 0.00 | 0.00 | 0.00 |
| weight-clip upper bound | primary | 0.0 / 15350 | 0.00 | 0.00 | 0.00 |
| weight-clip upper bound | weight_clip=[0.05, 50.0] | 0.0 / 15350 | 0.00 | 0.00 | 0.00 |
| alpha | alpha=0.01 | 0.0 / 15350 | 0.00 | 0.00 | 0.00 |
| alpha | alpha=0.025 | 0.0 / 15350 | 0.00 | 0.00 | 0.00 |
| alpha | primary | 0.0 / 15350 | 0.00 | 0.00 | 0.00 |
| alpha | alpha=0.1 | 0.0 / 15350 | 0.00 | 0.00 | 0.00 |
| alpha | alpha=0.2 | 0.0 / 15350 | 0.00 | 0.00 | 0.00 |

## One factor at a time: PatchCore, randomized route

| Factor | Configuration | Automatic decisions | Coverage | FAR | Escape |
|---|---|---:|---:|---:|---:|
| neighbors k | neighbors=3 | 1199.0 / 15350 | 7.81 | 0.24 | 6.49 |
| neighbors k | primary | 1204.0 / 15350 | 7.84 | 0.24 | 6.72 |
| neighbors k | neighbors=10 | 1209.0 / 15350 | 7.88 | 0.24 | 6.79 |
| neighbors k | neighbors=20 | 1243.0 / 15350 | 8.10 | 0.25 | 7.07 |
| support quantile | support_quantile=0.9 | 1097.0 / 15350 | 7.15 | 0.21 | 5.87 |
| support quantile | primary | 1204.0 / 15350 | 7.84 | 0.24 | 6.72 |
| support quantile | support_quantile=0.99 | 1445.0 / 15350 | 9.41 | 0.31 | 8.37 |
| PCA components | pca_components=8 | 2535.0 / 15350 | 16.51 | 0.59 | 16.48 |
| PCA components | pca_components=16 | 1005.0 / 15350 | 6.55 | 0.20 | 5.61 |
| PCA components | primary | 1204.0 / 15350 | 7.84 | 0.24 | 6.72 |
| PCA components | pca_components=64 | 1457.0 / 15350 | 9.49 | 0.28 | 8.11 |
| weight-clip upper bound | weight_clip=[0.05, 5.0] | 1204.0 / 15350 | 7.84 | 0.13 | 6.67 |
| weight-clip upper bound | weight_clip=[0.05, 10.0] | 1204.0 / 15350 | 7.84 | 0.17 | 6.71 |
| weight-clip upper bound | primary | 1204.0 / 15350 | 7.84 | 0.24 | 6.72 |
| weight-clip upper bound | weight_clip=[0.05, 50.0] | 1204.0 / 15350 | 7.84 | 0.32 | 6.72 |
| alpha | alpha=0.01 | 1204.0 / 15350 | 7.84 | 0.02 | 7.01 |
| alpha | alpha=0.025 | 1204.0 / 15350 | 7.84 | 0.07 | 6.90 |
| alpha | primary | 1204.0 / 15350 | 7.84 | 0.24 | 6.72 |
| alpha | alpha=0.1 | 1204.0 / 15350 | 7.84 | 0.66 | 6.33 |
| alpha | alpha=0.2 | 1204.0 / 15350 | 7.84 | 1.55 | 5.56 |

## Pareto front (coverage up, escape down): all, deterministic route

| Configuration | ESS threshold | Coverage | FAR | Escape |
|---|---:|---:|---:|---:|
| alpha=0.2 | 0.30 | 0.09 | 0.07 | 0.00 |
| alpha=0.2, support_quantile=0.99 | 0.30 | 0.09 | 0.07 | 0.00 |
| pca_components=16 | 0.40 | 0.13 | 0.02 | 0.01 |
| weight_clip=[0.05, 5.0] | 0.30 | 0.20 | 0.07 | 0.02 |
| neighbors=20 | 0.25 | 0.30 | 0.07 | 0.05 |
| support_quantile=0.99 | 0.25 | 0.32 | 0.08 | 0.06 |
| weight_clip=[0.05, 5.0] | 0.25 | 0.46 | 0.12 | 0.07 |
| pca_components=64 | 0.15 | 0.62 | 0.18 | 0.09 |
| alpha=0.2, support_quantile=0.9 | 0.20 | 0.69 | 0.15 | 0.12 |
| alpha=0.2, support_quantile=0.99 | 0.20 | 0.79 | 0.19 | 0.13 |
| alpha=0.2, support_quantile=0.9 | 0.15 | 1.11 | 0.36 | 0.14 |
| alpha=0.2, support_quantile=0.99 | 0.15 | 1.33 | 0.53 | 0.17 |
| pca_components=64 | 0.00 | 1.48 | 0.42 | 0.21 |
| weight_clip=[0.05, 10.0] | 0.05 | 1.56 | 0.41 | 0.26 |
| weight_clip=[0.05, 10.0] | 0.00 | 1.61 | 0.42 | 0.27 |
| support_quantile=0.99 | 0.05 | 1.66 | 0.50 | 0.30 |
| weight_clip=[0.05, 50.0] | 0.00 | 1.79 | 0.55 | 0.31 |
| alpha=0.1, support_quantile=0.9 | 0.05 | 1.80 | 0.48 | 0.31 |
| alpha=0.2, support_quantile=0.9 | 0.05 | 2.18 | 0.66 | 0.32 |
| alpha=0.2, support_quantile=0.9 | 0.00 | 2.29 | 0.71 | 0.33 |
| alpha=0.2, support_quantile=0.99 | 0.05 | 2.53 | 0.89 | 0.38 |
| alpha=0.2, support_quantile=0.99 | 0.00 | 2.64 | 0.96 | 0.39 |
| pca_components=8 | 0.30 | 2.66 | 0.36 | 0.98 |
| pca_components=8 | 0.15 | 3.04 | 0.49 | 1.10 |
| pca_components=8 | 0.10 | 3.06 | 0.49 | 1.11 |
| pca_components=8 | 0.00 | 3.42 | 0.65 | 1.17 |

## Pareto front (coverage up, escape down): all, randomized route

| Configuration | ESS threshold | Coverage | FAR | Escape |
|---|---:|---:|---:|---:|
| alpha=0.2, support_quantile=0.9 | 0.50 | 5.94 | 1.33 | 3.97 |
| alpha=0.2, support_quantile=0.9 | 0.40 | 6.53 | 1.48 | 4.35 |
| alpha=0.2 | 0.40 | 7.00 | 1.56 | 4.86 |
| alpha=0.2, support_quantile=0.99 | 0.50 | 7.29 | 1.56 | 5.34 |
| alpha=0.2, support_quantile=0.9 | 0.30 | 8.34 | 1.94 | 5.56 |
| alpha=0.2 | 0.30 | 8.87 | 2.02 | 6.12 |
| alpha=0.2, support_quantile=0.9 | 0.25 | 9.78 | 2.20 | 6.55 |
| alpha=0.2, support_quantile=0.99 | 0.30 | 9.87 | 2.18 | 7.18 |
| alpha=0.2 | 0.25 | 10.65 | 2.36 | 7.40 |
| alpha=0.2, support_quantile=0.9 | 0.20 | 11.22 | 2.35 | 7.46 |
| alpha=0.2 | 0.20 | 12.19 | 2.51 | 8.39 |
| alpha=0.2, support_quantile=0.9 | 0.15 | 13.07 | 2.83 | 8.44 |
| alpha=0.2, support_quantile=0.9 | 0.10 | 13.77 | 2.92 | 8.73 |
| alpha=0.2 | 0.15 | 14.27 | 3.11 | 9.49 |
| alpha=0.2 | 0.10 | 15.13 | 3.24 | 9.86 |
| alpha=0.2, support_quantile=0.9 | 0.05 | 16.94 | 3.74 | 10.41 |
| alpha=0.2, support_quantile=0.9 | 0.00 | 17.59 | 3.98 | 10.78 |
| alpha=0.2 | 0.05 | 19.02 | 4.37 | 11.95 |
| alpha=0.2 | 0.00 | 19.77 | 4.66 | 12.36 |
| alpha=0.2, support_quantile=0.99 | 0.05 | 23.06 | 5.94 | 14.50 |
| alpha=0.2, support_quantile=0.99 | 0.00 | 24.06 | 6.35 | 15.03 |

## Pareto front (coverage up, escape down): EfficientAD-S, deterministic route

| Configuration | ESS threshold | Coverage | FAR | Escape |
|---|---:|---:|---:|---:|
| alpha=0.2 | 0.30 | 0.19 | 0.13 | 0.00 |
| alpha=0.2, support_quantile=0.99 | 0.30 | 0.19 | 0.13 | 0.00 |
| weight_clip=[0.05, 5.0] | 0.30 | 0.39 | 0.14 | 0.03 |
| neighbors=20 | 0.20 | 0.61 | 0.13 | 0.09 |
| neighbors=20 | 0.25 | 0.61 | 0.13 | 0.09 |
| pca_components=64 | 0.15 | 0.85 | 0.34 | 0.11 |
| weight_clip=[0.05, 10.0] | 0.20 | 0.94 | 0.27 | 0.14 |
| neighbors=20 | 0.15 | 1.20 | 0.38 | 0.19 |
| support_quantile=0.99 | 0.15 | 1.28 | 0.47 | 0.20 |
| alpha=0.2, support_quantile=0.9 | 0.15 | 1.75 | 0.70 | 0.22 |
| alpha=0.2, support_quantile=0.99 | 0.15 | 2.17 | 1.02 | 0.27 |
| alpha=0.1, support_quantile=0.9 | 0.00 | 2.27 | 0.77 | 0.39 |
| alpha=0.1, support_quantile=0.9 | 0.05 | 2.27 | 0.77 | 0.39 |
| alpha=0.2, support_quantile=0.9 | 0.00 | 2.73 | 1.11 | 0.43 |
| alpha=0.2, support_quantile=0.9 | 0.05 | 2.73 | 1.11 | 0.43 |
| alpha=0.2, support_quantile=0.99 | 0.00 | 3.38 | 1.56 | 0.54 |
| alpha=0.2, support_quantile=0.99 | 0.05 | 3.38 | 1.56 | 0.54 |
| pca_components=8 | 0.00 | 4.42 | 1.19 | 1.31 |

## Pareto front (coverage up, escape down): EfficientAD-S, randomized route

| Configuration | ESS threshold | Coverage | FAR | Escape |
|---|---:|---:|---:|---:|
| alpha=0.2, support_quantile=0.9 | 0.50 | 6.02 | 1.46 | 4.03 |
| alpha=0.2 | 0.50 | 6.21 | 1.48 | 4.28 |
| alpha=0.2, support_quantile=0.99 | 0.50 | 6.48 | 1.49 | 4.73 |
| alpha=0.2, support_quantile=0.9 | 0.40 | 7.19 | 1.77 | 4.78 |
| alpha=0.2 | 0.40 | 7.44 | 1.80 | 5.10 |
| alpha=0.2, support_quantile=0.99 | 0.40 | 7.76 | 1.81 | 5.64 |
| pca_components=8 | 0.50 | 7.84 | 0.82 | 5.81 |
| alpha=0.2, support_quantile=0.9 | 0.30 | 9.54 | 2.44 | 6.27 |
| alpha=0.2 | 0.30 | 9.90 | 2.49 | 6.69 |
| alpha=0.2, support_quantile=0.9 | 0.20 | 11.13 | 2.71 | 7.33 |
| alpha=0.2, support_quantile=0.9 | 0.25 | 11.13 | 2.71 | 7.33 |
| pca_components=8 | 0.40 | 11.43 | 1.53 | 7.57 |
| alpha=0.2 | 0.20 | 12.18 | 2.92 | 8.31 |
| alpha=0.2 | 0.25 | 12.18 | 2.92 | 8.31 |
| alpha=0.2, support_quantile=0.9 | 0.15 | 13.54 | 3.52 | 8.37 |
| alpha=0.2, support_quantile=0.9 | 0.10 | 14.14 | 3.57 | 8.71 |
| alpha=0.2 | 0.15 | 15.06 | 3.95 | 9.58 |
| alpha=0.2 | 0.10 | 15.88 | 4.06 | 10.04 |
| alpha=0.2, support_quantile=0.9 | 0.00 | 16.91 | 4.60 | 10.23 |
| alpha=0.2, support_quantile=0.9 | 0.05 | 16.91 | 4.60 | 10.23 |
| alpha=0.2, support_quantile=0.99 | 0.15 | 17.32 | 4.86 | 11.17 |
| alpha=0.2, support_quantile=0.99 | 0.10 | 18.46 | 5.17 | 11.68 |
| alpha=0.2 | 0.00 | 19.64 | 5.58 | 12.14 |
| alpha=0.2 | 0.05 | 19.64 | 5.58 | 12.14 |
| pca_components=8 | 0.05 | 20.78 | 2.90 | 14.42 |
| alpha=0.2, support_quantile=0.99 | 0.00 | 24.30 | 7.88 | 14.57 |
| alpha=0.2, support_quantile=0.99 | 0.05 | 24.30 | 7.88 | 14.57 |

## Pareto front (coverage up, escape down): PatchCore, deterministic route

| Configuration | ESS threshold | Coverage | FAR | Escape |
|---|---:|---:|---:|---:|
| alpha=0.2 | 0.25 | 0.02 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.9 | 0.25 | 0.02 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.99 | 0.25 | 0.02 | 0.00 | 0.00 |
| pca_components=16 | 0.30 | 0.16 | 0.00 | 0.02 |
| pca_components=16 | 0.40 | 0.16 | 0.00 | 0.02 |
| pca_components=16 | 0.20 | 0.32 | 0.01 | 0.03 |
| pca_components=16 | 0.25 | 0.32 | 0.01 | 0.03 |
| alpha=0.2 | 0.15 | 0.49 | 0.03 | 0.06 |
| alpha=0.2, support_quantile=0.99 | 0.15 | 0.49 | 0.03 | 0.06 |
| alpha=0.2 | 0.10 | 0.77 | 0.07 | 0.08 |
| alpha=0.2, support_quantile=0.99 | 0.10 | 0.77 | 0.07 | 0.08 |
| pca_components=64 | 0.05 | 0.95 | 0.10 | 0.16 |
| pca_components=64 | 0.00 | 1.39 | 0.23 | 0.17 |
| alpha=0.2, support_quantile=0.99 | 0.05 | 1.67 | 0.23 | 0.22 |
| alpha=0.2, support_quantile=0.99 | 0.00 | 1.90 | 0.36 | 0.24 |
| pca_components=8 | 0.15 | 1.97 | 0.09 | 0.90 |
| pca_components=8 | 0.20 | 1.97 | 0.09 | 0.90 |
| pca_components=8 | 0.25 | 1.97 | 0.09 | 0.90 |
| pca_components=8 | 0.10 | 1.99 | 0.09 | 0.91 |
| pca_components=8 | 0.00 | 2.42 | 0.11 | 1.04 |
| pca_components=8 | 0.05 | 2.42 | 0.11 | 1.04 |

## Pareto front (coverage up, escape down): PatchCore, randomized route

| Configuration | ESS threshold | Coverage | FAR | Escape |
|---|---:|---:|---:|---:|
| pca_components=16 | 0.50 | 4.51 | 0.17 | 3.88 |
| alpha=0.2, support_quantile=0.9 | 0.40 | 5.87 | 1.20 | 3.92 |
| alpha=0.2, support_quantile=0.9 | 0.50 | 5.87 | 1.20 | 3.92 |
| alpha=0.2 | 0.40 | 6.56 | 1.31 | 4.62 |
| alpha=0.2 | 0.50 | 6.56 | 1.31 | 4.62 |
| alpha=0.2, support_quantile=0.9 | 0.30 | 7.15 | 1.44 | 4.85 |
| alpha=0.2 | 0.30 | 7.84 | 1.55 | 5.56 |
| alpha=0.2, support_quantile=0.9 | 0.25 | 8.42 | 1.69 | 5.78 |
| alpha=0.2 | 0.25 | 9.13 | 1.80 | 6.50 |
| alpha=0.2, support_quantile=0.99 | 0.30 | 9.41 | 1.86 | 6.93 |
| alpha=0.2, support_quantile=0.9 | 0.20 | 11.32 | 1.98 | 7.59 |
| alpha=0.2 | 0.20 | 12.20 | 2.10 | 8.48 |
| alpha=0.2, support_quantile=0.9 | 0.15 | 12.59 | 2.15 | 8.51 |
| alpha=0.2, support_quantile=0.9 | 0.10 | 13.40 | 2.27 | 8.76 |
| alpha=0.2 | 0.15 | 13.48 | 2.28 | 9.40 |
| alpha=0.2 | 0.10 | 14.37 | 2.42 | 9.69 |
| alpha=0.2, support_quantile=0.9 | 0.05 | 16.97 | 2.88 | 10.59 |
| alpha=0.2, support_quantile=0.9 | 0.00 | 18.27 | 3.36 | 11.33 |
| alpha=0.2 | 0.05 | 18.40 | 3.16 | 11.76 |
| alpha=0.2 | 0.00 | 19.90 | 3.74 | 12.57 |
| alpha=0.2, support_quantile=0.99 | 0.05 | 21.82 | 4.01 | 14.42 |
| alpha=0.2, support_quantile=0.99 | 0.00 | 23.81 | 4.81 | 15.49 |
| pca_components=8 | 0.00 | 25.99 | 0.83 | 24.42 |
| pca_components=8 | 0.05 | 25.99 | 0.83 | 24.42 |

## Prospective reference/query split

The prospective pool fits the density ratio on a random half of each target batch and audits only the disjoint other half.

| Scope | Pool | Route | Target images | Coverage | FAR | Escape |
|---|---|---|---:|---:|---:|---:|
| EfficientAD-S | prospective | deterministic | 7675 | 0.05 | 0.00 | 0.00 |
| EfficientAD-S | prospective | randomized | 7675 | 7.52 | 0.42 | 6.16 |
| EfficientAD-S | transductive | deterministic | 15350 | 0.08 | 0.02 | 0.00 |
| EfficientAD-S | transductive | randomized | 15350 | 9.90 | 0.64 | 8.21 |
| PatchCore | prospective | deterministic | 7675 | 0.00 | 0.00 | 0.00 |
| PatchCore | prospective | randomized | 7675 | 5.47 | 0.20 | 4.48 |
| PatchCore | transductive | deterministic | 15350 | 0.00 | 0.00 | 0.00 |
| PatchCore | transductive | randomized | 15350 | 7.84 | 0.24 | 6.72 |
| all | prospective | deterministic | 15350 | 0.03 | 0.00 | 0.00 |
| all | prospective | randomized | 15350 | 6.50 | 0.31 | 5.32 |
| all | transductive | deterministic | 30700 | 0.04 | 0.01 | 0.00 |
| all | transductive | randomized | 30700 | 8.87 | 0.44 | 7.46 |
