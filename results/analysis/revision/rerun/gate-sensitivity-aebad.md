# Gate Sensitivity and Risk-Coverage Frontier (AeBAD-S, 6 runs)

6 runs, target shifts only, pooled over runs. Each row changes one parameter from the primary configuration (alpha 0.05, ESS 0.30, support quantile 0.95, k 5, 32 PCA components, weight clip [0.05, 20]). Rates are percentages of all target images (coverage), all normal images (FAR) and all anomalous images (escape).

## One factor at a time: all, deterministic route

| Factor | Configuration | Automatic decisions | Coverage | FAR | Escape |
|---|---|---:|---:|---:|---:|
| neighbors k | neighbors=3 | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| neighbors k | primary | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| neighbors k | neighbors=10 | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| neighbors k | neighbors=20 | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| support quantile | support_quantile=0.9 | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| support quantile | primary | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| support quantile | support_quantile=0.99 | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| PCA components | pca_components=8 | 264.0 / 5700 | 4.63 | 0.71 | 4.11 |
| PCA components | pca_components=16 | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| PCA components | primary | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| PCA components | pca_components=64 | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| weight-clip upper bound | weight_clip=[0.05, 5.0] | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| weight-clip upper bound | weight_clip=[0.05, 10.0] | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| weight-clip upper bound | primary | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| weight-clip upper bound | weight_clip=[0.05, 50.0] | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| alpha | alpha=0.01 | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| alpha | alpha=0.025 | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| alpha | primary | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| alpha | alpha=0.1 | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |
| alpha | alpha=0.2 | 0.0 / 5700 | 0.00 | 0.00 | 0.00 |

## One factor at a time: all, randomized route

| Factor | Configuration | Automatic decisions | Coverage | FAR | Escape |
|---|---|---:|---:|---:|---:|
| neighbors k | neighbors=3 | 831.0 / 5700 | 14.58 | 0.59 | 13.72 |
| neighbors k | primary | 894.0 / 5700 | 15.68 | 0.66 | 14.61 |
| neighbors k | neighbors=10 | 978.0 / 5700 | 17.16 | 0.76 | 15.69 |
| neighbors k | neighbors=20 | 1371.0 / 5700 | 24.05 | 1.02 | 22.52 |
| support quantile | support_quantile=0.9 | 504.0 / 5700 | 8.84 | 0.33 | 8.37 |
| support quantile | primary | 894.0 / 5700 | 15.68 | 0.66 | 14.61 |
| support quantile | support_quantile=0.99 | 1641.0 / 5700 | 28.79 | 1.21 | 27.18 |
| PCA components | pca_components=8 | 1095.0 / 5700 | 19.21 | 1.60 | 17.32 |
| PCA components | pca_components=16 | 869.0 / 5700 | 15.25 | 0.69 | 14.06 |
| PCA components | primary | 894.0 / 5700 | 15.68 | 0.66 | 14.61 |
| PCA components | pca_components=64 | 612.0 / 5700 | 10.74 | 0.31 | 11.17 |
| weight-clip upper bound | weight_clip=[0.05, 5.0] | 894.0 / 5700 | 15.68 | 0.58 | 14.40 |
| weight-clip upper bound | weight_clip=[0.05, 10.0] | 894.0 / 5700 | 15.68 | 0.62 | 14.54 |
| weight-clip upper bound | primary | 894.0 / 5700 | 15.68 | 0.66 | 14.61 |
| weight-clip upper bound | weight_clip=[0.05, 50.0] | 894.0 / 5700 | 15.68 | 0.72 | 14.64 |
| alpha | alpha=0.01 | 894.0 / 5700 | 15.68 | 0.03 | 15.34 |
| alpha | alpha=0.025 | 894.0 / 5700 | 15.68 | 0.22 | 15.08 |
| alpha | primary | 894.0 / 5700 | 15.68 | 0.66 | 14.61 |
| alpha | alpha=0.1 | 894.0 / 5700 | 15.68 | 1.62 | 13.63 |
| alpha | alpha=0.2 | 894.0 / 5700 | 15.68 | 3.64 | 11.70 |

## One factor at a time: EfficientAD-S, deterministic route

| Factor | Configuration | Automatic decisions | Coverage | FAR | Escape |
|---|---|---:|---:|---:|---:|
| neighbors k | neighbors=3 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| neighbors k | primary | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| neighbors k | neighbors=10 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| neighbors k | neighbors=20 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| support quantile | support_quantile=0.9 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| support quantile | primary | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| support quantile | support_quantile=0.99 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| PCA components | pca_components=8 | 264.0 / 2850 | 9.26 | 1.41 | 8.21 |
| PCA components | pca_components=16 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| PCA components | primary | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| PCA components | pca_components=64 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| weight-clip upper bound | weight_clip=[0.05, 5.0] | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| weight-clip upper bound | weight_clip=[0.05, 10.0] | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| weight-clip upper bound | primary | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| weight-clip upper bound | weight_clip=[0.05, 50.0] | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| alpha | alpha=0.01 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| alpha | alpha=0.025 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| alpha | primary | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| alpha | alpha=0.1 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| alpha | alpha=0.2 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |

## One factor at a time: EfficientAD-S, randomized route

| Factor | Configuration | Automatic decisions | Coverage | FAR | Escape |
|---|---|---:|---:|---:|---:|
| neighbors k | neighbors=3 | 219.0 / 2850 | 7.68 | 0.38 | 7.24 |
| neighbors k | primary | 264.0 / 2850 | 9.26 | 0.44 | 8.75 |
| neighbors k | neighbors=10 | 297.0 / 2850 | 10.42 | 0.46 | 10.11 |
| neighbors k | neighbors=20 | 477.0 / 2850 | 16.74 | 0.66 | 16.95 |
| support quantile | support_quantile=0.9 | 87.0 / 2850 | 3.05 | 0.11 | 3.13 |
| support quantile | primary | 264.0 / 2850 | 9.26 | 0.44 | 8.75 |
| support quantile | support_quantile=0.99 | 519.0 / 2850 | 18.21 | 0.75 | 18.17 |
| PCA components | pca_components=8 | 858.0 / 2850 | 30.11 | 2.70 | 28.20 |
| PCA components | pca_components=16 | 444.0 / 2850 | 15.58 | 0.63 | 15.58 |
| PCA components | primary | 264.0 / 2850 | 9.26 | 0.44 | 8.75 |
| PCA components | pca_components=64 | 171.0 / 2850 | 6.00 | 0.25 | 6.00 |
| weight-clip upper bound | weight_clip=[0.05, 5.0] | 264.0 / 2850 | 9.26 | 0.39 | 8.59 |
| weight-clip upper bound | weight_clip=[0.05, 10.0] | 264.0 / 2850 | 9.26 | 0.43 | 8.69 |
| weight-clip upper bound | primary | 264.0 / 2850 | 9.26 | 0.44 | 8.75 |
| weight-clip upper bound | weight_clip=[0.05, 50.0] | 264.0 / 2850 | 9.26 | 0.46 | 8.78 |
| alpha | alpha=0.01 | 264.0 / 2850 | 9.26 | 0.02 | 9.21 |
| alpha | alpha=0.025 | 264.0 / 2850 | 9.26 | 0.15 | 9.05 |
| alpha | primary | 264.0 / 2850 | 9.26 | 0.44 | 8.75 |
| alpha | alpha=0.1 | 264.0 / 2850 | 9.26 | 1.02 | 8.16 |
| alpha | alpha=0.2 | 264.0 / 2850 | 9.26 | 2.15 | 6.97 |

## One factor at a time: PatchCore, deterministic route

| Factor | Configuration | Automatic decisions | Coverage | FAR | Escape |
|---|---|---:|---:|---:|---:|
| neighbors k | neighbors=3 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| neighbors k | primary | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| neighbors k | neighbors=10 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| neighbors k | neighbors=20 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| support quantile | support_quantile=0.9 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| support quantile | primary | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| support quantile | support_quantile=0.99 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| PCA components | pca_components=8 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| PCA components | pca_components=16 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| PCA components | primary | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| PCA components | pca_components=64 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| weight-clip upper bound | weight_clip=[0.05, 5.0] | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| weight-clip upper bound | weight_clip=[0.05, 10.0] | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| weight-clip upper bound | primary | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| weight-clip upper bound | weight_clip=[0.05, 50.0] | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| alpha | alpha=0.01 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| alpha | alpha=0.025 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| alpha | primary | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| alpha | alpha=0.1 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |
| alpha | alpha=0.2 | 0.0 / 2850 | 0.00 | 0.00 | 0.00 |

## One factor at a time: PatchCore, randomized route

| Factor | Configuration | Automatic decisions | Coverage | FAR | Escape |
|---|---|---:|---:|---:|---:|
| neighbors k | neighbors=3 | 612.0 / 2850 | 21.47 | 0.79 | 20.19 |
| neighbors k | primary | 630.0 / 2850 | 22.11 | 0.87 | 20.47 |
| neighbors k | neighbors=10 | 681.0 / 2850 | 23.89 | 1.07 | 21.27 |
| neighbors k | neighbors=20 | 894.0 / 2850 | 31.37 | 1.39 | 28.10 |
| support quantile | support_quantile=0.9 | 417.0 / 2850 | 14.63 | 0.54 | 13.61 |
| support quantile | primary | 630.0 / 2850 | 22.11 | 0.87 | 20.47 |
| support quantile | support_quantile=0.99 | 1122.0 / 2850 | 39.37 | 1.67 | 36.19 |
| PCA components | pca_components=8 | 237.0 / 2850 | 8.32 | 0.51 | 6.44 |
| PCA components | pca_components=16 | 425.0 / 2850 | 14.91 | 0.75 | 12.55 |
| PCA components | primary | 630.0 / 2850 | 22.11 | 0.87 | 20.47 |
| PCA components | pca_components=64 | 441.0 / 2850 | 15.47 | 0.36 | 16.35 |
| weight-clip upper bound | weight_clip=[0.05, 5.0] | 630.0 / 2850 | 22.11 | 0.78 | 20.21 |
| weight-clip upper bound | weight_clip=[0.05, 10.0] | 630.0 / 2850 | 22.11 | 0.80 | 20.39 |
| weight-clip upper bound | primary | 630.0 / 2850 | 22.11 | 0.87 | 20.47 |
| weight-clip upper bound | weight_clip=[0.05, 50.0] | 630.0 / 2850 | 22.11 | 0.99 | 20.50 |
| alpha | alpha=0.01 | 630.0 / 2850 | 22.11 | 0.05 | 21.48 |
| alpha | alpha=0.025 | 630.0 / 2850 | 22.11 | 0.29 | 21.12 |
| alpha | primary | 630.0 / 2850 | 22.11 | 0.87 | 20.47 |
| alpha | alpha=0.1 | 630.0 / 2850 | 22.11 | 2.21 | 19.11 |
| alpha | alpha=0.2 | 630.0 / 2850 | 22.11 | 5.12 | 16.43 |

## Pareto front (coverage up, escape down): all, deterministic route

| Configuration | ESS threshold | Coverage | FAR | Escape |
|---|---:|---:|---:|---:|
| alpha=0.01 | 0.15 | 0.00 | 0.00 | 0.00 |
| alpha=0.01 | 0.20 | 0.00 | 0.00 | 0.00 |
| alpha=0.01 | 0.25 | 0.00 | 0.00 | 0.00 |
| alpha=0.01 | 0.30 | 0.00 | 0.00 | 0.00 |
| alpha=0.01 | 0.40 | 0.00 | 0.00 | 0.00 |
| alpha=0.01 | 0.50 | 0.00 | 0.00 | 0.00 |
| alpha=0.025 | 0.15 | 0.00 | 0.00 | 0.00 |
| alpha=0.025 | 0.20 | 0.00 | 0.00 | 0.00 |
| alpha=0.025 | 0.25 | 0.00 | 0.00 | 0.00 |
| alpha=0.025 | 0.30 | 0.00 | 0.00 | 0.00 |
| alpha=0.025 | 0.40 | 0.00 | 0.00 | 0.00 |
| alpha=0.025 | 0.50 | 0.00 | 0.00 | 0.00 |
| alpha=0.1 | 0.15 | 0.00 | 0.00 | 0.00 |
| alpha=0.1 | 0.20 | 0.00 | 0.00 | 0.00 |
| alpha=0.1 | 0.25 | 0.00 | 0.00 | 0.00 |
| alpha=0.1 | 0.30 | 0.00 | 0.00 | 0.00 |
| alpha=0.1 | 0.40 | 0.00 | 0.00 | 0.00 |
| alpha=0.1 | 0.50 | 0.00 | 0.00 | 0.00 |
| alpha=0.2 | 0.15 | 0.00 | 0.00 | 0.00 |
| alpha=0.2 | 0.20 | 0.00 | 0.00 | 0.00 |
| alpha=0.2 | 0.25 | 0.00 | 0.00 | 0.00 |
| alpha=0.2 | 0.30 | 0.00 | 0.00 | 0.00 |
| alpha=0.2 | 0.40 | 0.00 | 0.00 | 0.00 |
| alpha=0.2 | 0.50 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 10.0] | 0.15 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 10.0] | 0.20 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 10.0] | 0.25 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 10.0] | 0.30 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 10.0] | 0.40 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 10.0] | 0.50 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 5.0] | 0.20 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 5.0] | 0.25 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 5.0] | 0.30 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 5.0] | 0.40 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 5.0] | 0.50 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 50.0] | 0.15 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 50.0] | 0.20 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 50.0] | 0.25 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 50.0] | 0.30 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 50.0] | 0.40 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 50.0] | 0.50 | 0.00 | 0.00 | 0.00 |
| neighbors=10 | 0.15 | 0.00 | 0.00 | 0.00 |
| neighbors=10 | 0.20 | 0.00 | 0.00 | 0.00 |
| neighbors=10 | 0.25 | 0.00 | 0.00 | 0.00 |
| neighbors=10 | 0.30 | 0.00 | 0.00 | 0.00 |
| neighbors=10 | 0.40 | 0.00 | 0.00 | 0.00 |
| neighbors=10 | 0.50 | 0.00 | 0.00 | 0.00 |
| neighbors=20 | 0.15 | 0.00 | 0.00 | 0.00 |
| neighbors=20 | 0.20 | 0.00 | 0.00 | 0.00 |
| neighbors=20 | 0.25 | 0.00 | 0.00 | 0.00 |
| neighbors=20 | 0.30 | 0.00 | 0.00 | 0.00 |
| neighbors=20 | 0.40 | 0.00 | 0.00 | 0.00 |
| neighbors=20 | 0.50 | 0.00 | 0.00 | 0.00 |
| neighbors=3 | 0.15 | 0.00 | 0.00 | 0.00 |
| neighbors=3 | 0.20 | 0.00 | 0.00 | 0.00 |
| neighbors=3 | 0.25 | 0.00 | 0.00 | 0.00 |
| neighbors=3 | 0.30 | 0.00 | 0.00 | 0.00 |
| neighbors=3 | 0.40 | 0.00 | 0.00 | 0.00 |
| neighbors=3 | 0.50 | 0.00 | 0.00 | 0.00 |
| pca_components=16 | 0.20 | 0.00 | 0.00 | 0.00 |
| pca_components=16 | 0.25 | 0.00 | 0.00 | 0.00 |
| pca_components=16 | 0.30 | 0.00 | 0.00 | 0.00 |
| pca_components=16 | 0.40 | 0.00 | 0.00 | 0.00 |
| pca_components=16 | 0.50 | 0.00 | 0.00 | 0.00 |
| pca_components=64 | 0.10 | 0.00 | 0.00 | 0.00 |
| pca_components=64 | 0.15 | 0.00 | 0.00 | 0.00 |
| pca_components=64 | 0.20 | 0.00 | 0.00 | 0.00 |
| pca_components=64 | 0.25 | 0.00 | 0.00 | 0.00 |
| pca_components=64 | 0.30 | 0.00 | 0.00 | 0.00 |
| pca_components=64 | 0.40 | 0.00 | 0.00 | 0.00 |
| pca_components=64 | 0.50 | 0.00 | 0.00 | 0.00 |
| pca_components=8 | 0.40 | 0.00 | 0.00 | 0.00 |
| pca_components=8 | 0.50 | 0.00 | 0.00 | 0.00 |
| primary | 0.15 | 0.00 | 0.00 | 0.00 |
| primary | 0.20 | 0.00 | 0.00 | 0.00 |
| primary | 0.25 | 0.00 | 0.00 | 0.00 |
| primary | 0.30 | 0.00 | 0.00 | 0.00 |
| primary | 0.40 | 0.00 | 0.00 | 0.00 |
| primary | 0.50 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.9 | 0.15 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.9 | 0.20 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.9 | 0.25 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.9 | 0.30 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.9 | 0.40 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.9 | 0.50 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.9 | 0.15 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.9 | 0.20 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.9 | 0.25 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.9 | 0.30 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.9 | 0.40 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.9 | 0.50 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.9 | 0.15 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.9 | 0.20 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.9 | 0.25 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.9 | 0.30 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.9 | 0.40 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.9 | 0.50 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.99 | 0.15 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.99 | 0.20 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.99 | 0.25 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.99 | 0.30 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.99 | 0.40 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.99 | 0.50 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.99 | 0.15 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.99 | 0.20 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.99 | 0.25 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.99 | 0.30 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.99 | 0.40 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.99 | 0.50 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.99 | 0.15 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.99 | 0.20 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.99 | 0.25 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.99 | 0.30 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.99 | 0.40 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.99 | 0.50 | 0.00 | 0.00 | 0.00 |
| alpha=0.01 | 0.10 | 0.23 | 0.06 | 0.02 |
| alpha=0.025 | 0.10 | 0.32 | 0.06 | 0.10 |
| alpha=0.1, support_quantile=0.9 | 0.10 | 0.35 | 0.06 | 0.14 |
| alpha=0.2, support_quantile=0.9 | 0.10 | 0.47 | 0.13 | 0.17 |
| alpha=0.2, support_quantile=0.99 | 0.10 | 0.86 | 0.77 | 0.19 |
| pca_components=64 | 0.05 | 1.21 | 0.26 | 0.77 |
| pca_components=64 | 0.00 | 2.19 | 0.64 | 1.28 |
| alpha=0.01 | 0.05 | 2.74 | 0.06 | 1.98 |
| alpha=0.01 | 0.00 | 2.88 | 0.19 | 2.00 |
| pca_components=16 | 0.15 | 2.98 | 0.26 | 2.49 |
| alpha=0.025 | 0.05 | 4.39 | 0.64 | 3.14 |
| alpha=0.025 | 0.00 | 4.58 | 0.77 | 3.21 |
| weight_clip=[0.05, 5.0] | 0.10 | 4.77 | 0.71 | 3.48 |
| weight_clip=[0.05, 5.0] | 0.00 | 4.96 | 0.83 | 3.55 |
| weight_clip=[0.05, 5.0] | 0.05 | 4.96 | 0.83 | 3.55 |
| weight_clip=[0.05, 10.0] | 0.10 | 5.40 | 0.96 | 3.74 |
| weight_clip=[0.05, 10.0] | 0.00 | 5.63 | 1.09 | 3.82 |
| weight_clip=[0.05, 10.0] | 0.05 | 5.63 | 1.09 | 3.82 |
| support_quantile=0.9 | 0.05 | 5.67 | 0.90 | 4.01 |
| support_quantile=0.9 | 0.00 | 5.82 | 0.96 | 4.06 |
| neighbors=10 | 0.05 | 6.07 | 1.03 | 4.18 |
| neighbors=20 | 0.05 | 6.07 | 1.03 | 4.18 |
| support_quantile=0.99 | 0.05 | 6.28 | 1.28 | 4.20 |
| neighbors=10 | 0.00 | 6.32 | 1.22 | 4.25 |
| neighbors=20 | 0.00 | 6.32 | 1.22 | 4.25 |
| support_quantile=0.99 | 0.00 | 6.60 | 1.67 | 4.28 |
| weight_clip=[0.05, 50.0] | 0.00 | 6.68 | 1.28 | 4.44 |
| alpha=0.1, support_quantile=0.9 | 0.05 | 7.56 | 1.22 | 5.24 |
| alpha=0.1 | 0.05 | 7.98 | 1.47 | 5.36 |
| alpha=0.1, support_quantile=0.99 | 0.05 | 8.33 | 1.92 | 5.39 |
| alpha=0.1, support_quantile=0.99 | 0.00 | 8.75 | 2.37 | 5.51 |
| pca_components=16 | 0.05 | 8.84 | 0.71 | 7.37 |
| pca_components=16 | 0.00 | 9.21 | 0.90 | 7.49 |
| alpha=0.2, support_quantile=0.9 | 0.05 | 15.95 | 2.31 | 11.38 |
| alpha=0.2, support_quantile=0.9 | 0.00 | 16.25 | 2.37 | 11.43 |
| alpha=0.2 | 0.05 | 17.51 | 3.65 | 11.55 |
| alpha=0.2 | 0.00 | 17.96 | 3.85 | 11.59 |
| alpha=0.2, support_quantile=0.99 | 0.05 | 20.02 | 5.58 | 11.81 |
| alpha=0.2, support_quantile=0.99 | 0.00 | 20.56 | 6.03 | 11.86 |

## Pareto front (coverage up, escape down): all, randomized route

| Configuration | ESS threshold | Coverage | FAR | Escape |
|---|---:|---:|---:|---:|
| alpha=0.2, support_quantile=0.9 | 0.15 | 8.84 | 1.90 | 6.72 |
| alpha=0.2, support_quantile=0.9 | 0.20 | 8.84 | 1.90 | 6.72 |
| alpha=0.2, support_quantile=0.9 | 0.25 | 8.84 | 1.90 | 6.72 |
| alpha=0.2, support_quantile=0.9 | 0.30 | 8.84 | 1.90 | 6.72 |
| alpha=0.2, support_quantile=0.9 | 0.40 | 8.84 | 1.90 | 6.72 |
| alpha=0.2, support_quantile=0.9 | 0.50 | 8.84 | 1.90 | 6.72 |
| alpha=0.2, support_quantile=0.9 | 0.10 | 14.07 | 2.25 | 11.17 |
| alpha=0.2 | 0.15 | 15.68 | 3.64 | 11.70 |
| alpha=0.2 | 0.20 | 15.68 | 3.64 | 11.70 |
| alpha=0.2 | 0.25 | 15.68 | 3.64 | 11.70 |
| alpha=0.2 | 0.30 | 15.68 | 3.64 | 11.70 |
| alpha=0.2 | 0.40 | 15.68 | 3.64 | 11.70 |
| alpha=0.2 | 0.50 | 15.68 | 3.64 | 11.70 |
| neighbors=10 | 0.15 | 17.16 | 0.76 | 15.69 |
| neighbors=10 | 0.20 | 17.16 | 0.76 | 15.69 |
| neighbors=10 | 0.25 | 17.16 | 0.76 | 15.69 |
| neighbors=10 | 0.30 | 17.16 | 0.76 | 15.69 |
| neighbors=10 | 0.40 | 17.16 | 0.76 | 15.69 |
| neighbors=10 | 0.50 | 17.16 | 0.76 | 15.69 |
| pca_components=8 | 0.30 | 19.21 | 1.60 | 17.32 |
| alpha=0.2 | 0.10 | 23.82 | 4.91 | 18.19 |
| alpha=0.2, support_quantile=0.9 | 0.05 | 29.54 | 5.15 | 20.59 |
| alpha=0.2, support_quantile=0.9 | 0.00 | 32.16 | 5.35 | 22.26 |
| alpha=0.2 | 0.05 | 40.67 | 8.96 | 27.71 |
| alpha=0.2 | 0.00 | 44.74 | 9.83 | 30.11 |
| alpha=0.2, support_quantile=0.99 | 0.05 | 59.98 | 15.08 | 40.31 |
| alpha=0.2, support_quantile=0.99 | 0.00 | 66.00 | 17.25 | 43.53 |

## Pareto front (coverage up, escape down): EfficientAD-S, deterministic route

| Configuration | ESS threshold | Coverage | FAR | Escape |
|---|---:|---:|---:|---:|
| alpha=0.01 | 0.10 | 0.00 | 0.00 | 0.00 |
| alpha=0.01 | 0.15 | 0.00 | 0.00 | 0.00 |
| alpha=0.01 | 0.20 | 0.00 | 0.00 | 0.00 |
| alpha=0.01 | 0.25 | 0.00 | 0.00 | 0.00 |
| alpha=0.01 | 0.30 | 0.00 | 0.00 | 0.00 |
| alpha=0.01 | 0.40 | 0.00 | 0.00 | 0.00 |
| alpha=0.01 | 0.50 | 0.00 | 0.00 | 0.00 |
| alpha=0.025 | 0.10 | 0.00 | 0.00 | 0.00 |
| alpha=0.025 | 0.15 | 0.00 | 0.00 | 0.00 |
| alpha=0.025 | 0.20 | 0.00 | 0.00 | 0.00 |
| alpha=0.025 | 0.25 | 0.00 | 0.00 | 0.00 |
| alpha=0.025 | 0.30 | 0.00 | 0.00 | 0.00 |
| alpha=0.025 | 0.40 | 0.00 | 0.00 | 0.00 |
| alpha=0.025 | 0.50 | 0.00 | 0.00 | 0.00 |
| alpha=0.1 | 0.10 | 0.00 | 0.00 | 0.00 |
| alpha=0.1 | 0.15 | 0.00 | 0.00 | 0.00 |
| alpha=0.1 | 0.20 | 0.00 | 0.00 | 0.00 |
| alpha=0.1 | 0.25 | 0.00 | 0.00 | 0.00 |
| alpha=0.1 | 0.30 | 0.00 | 0.00 | 0.00 |
| alpha=0.1 | 0.40 | 0.00 | 0.00 | 0.00 |
| alpha=0.1 | 0.50 | 0.00 | 0.00 | 0.00 |
| alpha=0.2 | 0.10 | 0.00 | 0.00 | 0.00 |
| alpha=0.2 | 0.15 | 0.00 | 0.00 | 0.00 |
| alpha=0.2 | 0.20 | 0.00 | 0.00 | 0.00 |
| alpha=0.2 | 0.25 | 0.00 | 0.00 | 0.00 |
| alpha=0.2 | 0.30 | 0.00 | 0.00 | 0.00 |
| alpha=0.2 | 0.40 | 0.00 | 0.00 | 0.00 |
| alpha=0.2 | 0.50 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 10.0] | 0.15 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 10.0] | 0.20 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 10.0] | 0.25 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 10.0] | 0.30 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 10.0] | 0.40 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 10.0] | 0.50 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 5.0] | 0.20 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 5.0] | 0.25 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 5.0] | 0.30 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 5.0] | 0.40 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 5.0] | 0.50 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 50.0] | 0.10 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 50.0] | 0.15 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 50.0] | 0.20 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 50.0] | 0.25 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 50.0] | 0.30 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 50.0] | 0.40 | 0.00 | 0.00 | 0.00 |
| weight_clip=[0.05, 50.0] | 0.50 | 0.00 | 0.00 | 0.00 |
| neighbors=10 | 0.10 | 0.00 | 0.00 | 0.00 |
| neighbors=10 | 0.15 | 0.00 | 0.00 | 0.00 |
| neighbors=10 | 0.20 | 0.00 | 0.00 | 0.00 |
| neighbors=10 | 0.25 | 0.00 | 0.00 | 0.00 |
| neighbors=10 | 0.30 | 0.00 | 0.00 | 0.00 |
| neighbors=10 | 0.40 | 0.00 | 0.00 | 0.00 |
| neighbors=10 | 0.50 | 0.00 | 0.00 | 0.00 |
| neighbors=20 | 0.10 | 0.00 | 0.00 | 0.00 |
| neighbors=20 | 0.15 | 0.00 | 0.00 | 0.00 |
| neighbors=20 | 0.20 | 0.00 | 0.00 | 0.00 |
| neighbors=20 | 0.25 | 0.00 | 0.00 | 0.00 |
| neighbors=20 | 0.30 | 0.00 | 0.00 | 0.00 |
| neighbors=20 | 0.40 | 0.00 | 0.00 | 0.00 |
| neighbors=20 | 0.50 | 0.00 | 0.00 | 0.00 |
| neighbors=3 | 0.10 | 0.00 | 0.00 | 0.00 |
| neighbors=3 | 0.15 | 0.00 | 0.00 | 0.00 |
| neighbors=3 | 0.20 | 0.00 | 0.00 | 0.00 |
| neighbors=3 | 0.25 | 0.00 | 0.00 | 0.00 |
| neighbors=3 | 0.30 | 0.00 | 0.00 | 0.00 |
| neighbors=3 | 0.40 | 0.00 | 0.00 | 0.00 |
| neighbors=3 | 0.50 | 0.00 | 0.00 | 0.00 |
| pca_components=16 | 0.20 | 0.00 | 0.00 | 0.00 |
| pca_components=16 | 0.25 | 0.00 | 0.00 | 0.00 |
| pca_components=16 | 0.30 | 0.00 | 0.00 | 0.00 |
| pca_components=16 | 0.40 | 0.00 | 0.00 | 0.00 |
| pca_components=16 | 0.50 | 0.00 | 0.00 | 0.00 |
| pca_components=64 | 0.10 | 0.00 | 0.00 | 0.00 |
| pca_components=64 | 0.15 | 0.00 | 0.00 | 0.00 |
| pca_components=64 | 0.20 | 0.00 | 0.00 | 0.00 |
| pca_components=64 | 0.25 | 0.00 | 0.00 | 0.00 |
| pca_components=64 | 0.30 | 0.00 | 0.00 | 0.00 |
| pca_components=64 | 0.40 | 0.00 | 0.00 | 0.00 |
| pca_components=64 | 0.50 | 0.00 | 0.00 | 0.00 |
| pca_components=8 | 0.40 | 0.00 | 0.00 | 0.00 |
| pca_components=8 | 0.50 | 0.00 | 0.00 | 0.00 |
| primary | 0.10 | 0.00 | 0.00 | 0.00 |
| primary | 0.15 | 0.00 | 0.00 | 0.00 |
| primary | 0.20 | 0.00 | 0.00 | 0.00 |
| primary | 0.25 | 0.00 | 0.00 | 0.00 |
| primary | 0.30 | 0.00 | 0.00 | 0.00 |
| primary | 0.40 | 0.00 | 0.00 | 0.00 |
| primary | 0.50 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.9 | 0.10 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.9 | 0.15 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.9 | 0.20 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.9 | 0.25 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.9 | 0.30 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.9 | 0.40 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.9 | 0.50 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.9 | 0.10 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.9 | 0.15 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.9 | 0.20 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.9 | 0.25 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.9 | 0.30 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.9 | 0.40 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.9 | 0.50 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.9 | 0.10 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.9 | 0.15 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.9 | 0.20 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.9 | 0.25 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.9 | 0.30 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.9 | 0.40 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.9 | 0.50 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.99 | 0.10 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.99 | 0.15 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.99 | 0.20 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.99 | 0.25 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.99 | 0.30 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.99 | 0.40 | 0.00 | 0.00 | 0.00 |
| support_quantile=0.99 | 0.50 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.99 | 0.10 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.99 | 0.15 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.99 | 0.20 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.99 | 0.25 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.99 | 0.30 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.99 | 0.40 | 0.00 | 0.00 | 0.00 |
| alpha=0.1, support_quantile=0.99 | 0.50 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.99 | 0.10 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.99 | 0.15 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.99 | 0.20 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.99 | 0.25 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.99 | 0.30 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.99 | 0.40 | 0.00 | 0.00 | 0.00 |
| alpha=0.2, support_quantile=0.99 | 0.50 | 0.00 | 0.00 | 0.00 |
| pca_components=64 | 0.05 | 2.14 | 0.51 | 1.45 |
| pca_components=64 | 0.00 | 3.51 | 0.77 | 2.46 |
| alpha=0.01 | 0.00 | 5.02 | 0.00 | 3.91 |
| alpha=0.01 | 0.05 | 5.02 | 0.00 | 3.91 |
| pca_components=16 | 0.15 | 5.30 | 0.26 | 4.69 |
| alpha=0.025 | 0.00 | 8.14 | 1.15 | 6.09 |
| alpha=0.025 | 0.05 | 8.14 | 1.15 | 6.09 |
| weight_clip=[0.05, 5.0] | 0.00 | 8.67 | 1.28 | 6.47 |
| weight_clip=[0.05, 5.0] | 0.05 | 8.67 | 1.28 | 6.47 |
| weight_clip=[0.05, 5.0] | 0.10 | 8.67 | 1.28 | 6.47 |
| weight_clip=[0.05, 5.0] | 0.15 | 8.67 | 1.28 | 6.47 |
| weight_clip=[0.05, 10.0] | 0.00 | 9.93 | 1.79 | 7.00 |
| weight_clip=[0.05, 10.0] | 0.05 | 9.93 | 1.79 | 7.00 |
| weight_clip=[0.05, 10.0] | 0.10 | 9.93 | 1.79 | 7.00 |
| support_quantile=0.9 | 0.00 | 10.70 | 1.67 | 7.68 |
| support_quantile=0.9 | 0.05 | 10.70 | 1.67 | 7.68 |
| neighbors=10 | 0.00 | 11.19 | 1.92 | 7.87 |
| neighbors=10 | 0.05 | 11.19 | 1.92 | 7.87 |
| neighbors=20 | 0.00 | 11.19 | 1.92 | 7.87 |
| neighbors=20 | 0.05 | 11.19 | 1.92 | 7.87 |
| support_quantile=0.99 | 0.00 | 11.40 | 2.31 | 7.92 |
| support_quantile=0.99 | 0.05 | 11.40 | 2.31 | 7.92 |
| weight_clip=[0.05, 50.0] | 0.00 | 11.93 | 2.05 | 8.26 |
| weight_clip=[0.05, 50.0] | 0.05 | 11.93 | 2.05 | 8.26 |
| alpha=0.1, support_quantile=0.9 | 0.00 | 14.42 | 2.31 | 10.19 |
| alpha=0.1, support_quantile=0.9 | 0.05 | 14.42 | 2.31 | 10.19 |
| alpha=0.1 | 0.00 | 14.95 | 2.69 | 10.34 |
| alpha=0.1 | 0.05 | 14.95 | 2.69 | 10.34 |
| alpha=0.1, support_quantile=0.99 | 0.00 | 15.30 | 3.08 | 10.39 |
| alpha=0.1, support_quantile=0.99 | 0.05 | 15.30 | 3.08 | 10.39 |
| pca_components=16 | 0.00 | 16.14 | 0.90 | 14.06 |
| pca_components=16 | 0.05 | 16.14 | 0.90 | 14.06 |
| pca_components=16 | 0.10 | 16.14 | 0.90 | 14.06 |
| alpha=0.2, support_quantile=0.9 | 0.00 | 30.95 | 4.36 | 22.42 |
| alpha=0.2, support_quantile=0.9 | 0.05 | 30.95 | 4.36 | 22.42 |
| alpha=0.2 | 0.00 | 33.68 | 6.67 | 22.71 |
| alpha=0.2 | 0.05 | 33.68 | 6.67 | 22.71 |
| alpha=0.2, support_quantile=0.99 | 0.00 | 38.32 | 9.62 | 23.24 |
| alpha=0.2, support_quantile=0.99 | 0.05 | 38.32 | 9.62 | 23.24 |

## Pareto front (coverage up, escape down): EfficientAD-S, randomized route

| Configuration | ESS threshold | Coverage | FAR | Escape |
|---|---:|---:|---:|---:|
| alpha=0.2, support_quantile=0.9 | 0.10 | 3.05 | 0.54 | 2.51 |
| alpha=0.2, support_quantile=0.9 | 0.15 | 3.05 | 0.54 | 2.51 |
| alpha=0.2, support_quantile=0.9 | 0.20 | 3.05 | 0.54 | 2.51 |
| alpha=0.2, support_quantile=0.9 | 0.25 | 3.05 | 0.54 | 2.51 |
| alpha=0.2, support_quantile=0.9 | 0.30 | 3.05 | 0.54 | 2.51 |
| alpha=0.2, support_quantile=0.9 | 0.40 | 3.05 | 0.54 | 2.51 |
| alpha=0.2, support_quantile=0.9 | 0.50 | 3.05 | 0.54 | 2.51 |
| pca_components=64 | 0.10 | 6.00 | 0.25 | 6.00 |
| pca_components=64 | 0.15 | 6.00 | 0.25 | 6.00 |
| pca_components=64 | 0.20 | 6.00 | 0.25 | 6.00 |
| pca_components=64 | 0.25 | 6.00 | 0.25 | 6.00 |
| pca_components=64 | 0.30 | 6.00 | 0.25 | 6.00 |
| pca_components=64 | 0.40 | 6.00 | 0.25 | 6.00 |
| pca_components=64 | 0.50 | 6.00 | 0.25 | 6.00 |
| alpha=0.2 | 0.10 | 9.26 | 2.15 | 6.97 |
| alpha=0.2 | 0.15 | 9.26 | 2.15 | 6.97 |
| alpha=0.2 | 0.20 | 9.26 | 2.15 | 6.97 |
| alpha=0.2 | 0.25 | 9.26 | 2.15 | 6.97 |
| alpha=0.2 | 0.30 | 9.26 | 2.15 | 6.97 |
| alpha=0.2 | 0.40 | 9.26 | 2.15 | 6.97 |
| alpha=0.2 | 0.50 | 9.26 | 2.15 | 6.97 |
| neighbors=10 | 0.10 | 10.42 | 0.46 | 10.11 |
| neighbors=10 | 0.15 | 10.42 | 0.46 | 10.11 |
| neighbors=10 | 0.20 | 10.42 | 0.46 | 10.11 |
| neighbors=10 | 0.25 | 10.42 | 0.46 | 10.11 |
| neighbors=10 | 0.30 | 10.42 | 0.46 | 10.11 |
| neighbors=10 | 0.40 | 10.42 | 0.46 | 10.11 |
| neighbors=10 | 0.50 | 10.42 | 0.46 | 10.11 |
| alpha=0.2, support_quantile=0.99 | 0.10 | 18.21 | 3.64 | 14.49 |
| alpha=0.2, support_quantile=0.99 | 0.15 | 18.21 | 3.64 | 14.49 |
| alpha=0.2, support_quantile=0.99 | 0.20 | 18.21 | 3.64 | 14.49 |
| alpha=0.2, support_quantile=0.99 | 0.25 | 18.21 | 3.64 | 14.49 |
| alpha=0.2, support_quantile=0.99 | 0.30 | 18.21 | 3.64 | 14.49 |
| alpha=0.2, support_quantile=0.99 | 0.40 | 18.21 | 3.64 | 14.49 |
| alpha=0.2, support_quantile=0.99 | 0.50 | 18.21 | 3.64 | 14.49 |
| pca_components=8 | 0.40 | 18.32 | 0.79 | 18.03 |
| pca_components=8 | 0.50 | 18.32 | 0.79 | 18.03 |
| alpha=0.2, support_quantile=0.9 | 0.00 | 34.00 | 6.34 | 21.36 |
| alpha=0.2, support_quantile=0.9 | 0.05 | 34.00 | 6.34 | 21.36 |
| alpha=0.2 | 0.00 | 42.95 | 10.25 | 26.02 |
| alpha=0.2 | 0.05 | 42.95 | 10.25 | 26.02 |
| alpha=0.2, support_quantile=0.99 | 0.00 | 56.53 | 14.71 | 33.91 |
| alpha=0.2, support_quantile=0.99 | 0.05 | 56.53 | 14.71 | 33.91 |

## Pareto front (coverage up, escape down): PatchCore, deterministic route

| Configuration | ESS threshold | Coverage | FAR | Escape |
|---|---:|---:|---:|---:|
| pca_components=8 | 0.10 | 0.07 | 0.00 | 0.00 |
| pca_components=8 | 0.15 | 0.07 | 0.00 | 0.00 |
| pca_components=8 | 0.20 | 0.07 | 0.00 | 0.00 |
| pca_components=8 | 0.25 | 0.07 | 0.00 | 0.00 |
| alpha=0.01 | 0.05 | 0.46 | 0.13 | 0.05 |
| alpha=0.01 | 0.10 | 0.46 | 0.13 | 0.05 |
| pca_components=64 | 0.00 | 0.88 | 0.51 | 0.10 |
| alpha=0.025 | 0.00 | 1.02 | 0.38 | 0.34 |
| alpha=0.2, support_quantile=0.99 | 0.05 | 1.72 | 1.54 | 0.39 |
| alpha=0.2, support_quantile=0.99 | 0.10 | 1.72 | 1.54 | 0.39 |
| alpha=0.2, support_quantile=0.99 | 0.00 | 2.81 | 2.44 | 0.48 |
| pca_components=8 | 0.05 | 3.51 | 1.15 | 1.64 |
| pca_components=8 | 0.00 | 5.12 | 1.41 | 2.80 |

## Pareto front (coverage up, escape down): PatchCore, randomized route

| Configuration | ESS threshold | Coverage | FAR | Escape |
|---|---:|---:|---:|---:|
| pca_components=8 | 0.30 | 8.32 | 0.51 | 6.44 |
| pca_components=8 | 0.40 | 8.32 | 0.51 | 6.44 |
| pca_components=8 | 0.50 | 8.32 | 0.51 | 6.44 |
| alpha=0.2, support_quantile=0.9 | 0.15 | 14.63 | 3.26 | 10.92 |
| alpha=0.2, support_quantile=0.9 | 0.20 | 14.63 | 3.26 | 10.92 |
| alpha=0.2, support_quantile=0.9 | 0.25 | 14.63 | 3.26 | 10.92 |
| alpha=0.2, support_quantile=0.9 | 0.30 | 14.63 | 3.26 | 10.92 |
| alpha=0.2, support_quantile=0.9 | 0.40 | 14.63 | 3.26 | 10.92 |
| alpha=0.2, support_quantile=0.9 | 0.50 | 14.63 | 3.26 | 10.92 |
| pca_components=16 | 0.20 | 14.91 | 0.75 | 12.55 |
| pca_components=16 | 0.25 | 14.91 | 0.75 | 12.55 |
| pca_components=16 | 0.30 | 14.91 | 0.75 | 12.55 |
| pca_components=16 | 0.40 | 14.91 | 0.75 | 12.55 |
| pca_components=16 | 0.50 | 14.91 | 0.75 | 12.55 |
| pca_components=64 | 0.10 | 15.47 | 0.36 | 16.35 |
| pca_components=64 | 0.15 | 15.47 | 0.36 | 16.35 |
| pca_components=64 | 0.20 | 15.47 | 0.36 | 16.35 |
| pca_components=64 | 0.25 | 15.47 | 0.36 | 16.35 |
| pca_components=64 | 0.30 | 15.47 | 0.36 | 16.35 |
| pca_components=64 | 0.40 | 15.47 | 0.36 | 16.35 |
| pca_components=64 | 0.50 | 15.47 | 0.36 | 16.35 |
| alpha=0.2 | 0.15 | 22.11 | 5.12 | 16.43 |
| alpha=0.2 | 0.20 | 22.11 | 5.12 | 16.43 |
| alpha=0.2 | 0.25 | 22.11 | 5.12 | 16.43 |
| alpha=0.2 | 0.30 | 22.11 | 5.12 | 16.43 |
| alpha=0.2 | 0.40 | 22.11 | 5.12 | 16.43 |
| alpha=0.2 | 0.50 | 22.11 | 5.12 | 16.43 |
| alpha=0.2, support_quantile=0.9 | 0.05 | 25.09 | 3.97 | 19.82 |
| alpha=0.2, support_quantile=0.9 | 0.10 | 25.09 | 3.97 | 19.82 |
| alpha=0.2, support_quantile=0.9 | 0.00 | 30.32 | 4.36 | 23.16 |
| neighbors=20 | 0.15 | 31.37 | 1.39 | 28.10 |
| neighbors=20 | 0.20 | 31.37 | 1.39 | 28.10 |
| neighbors=20 | 0.25 | 31.37 | 1.39 | 28.10 |
| neighbors=20 | 0.30 | 31.37 | 1.39 | 28.10 |
| neighbors=20 | 0.40 | 31.37 | 1.39 | 28.10 |
| neighbors=20 | 0.50 | 31.37 | 1.39 | 28.10 |
| alpha=0.2, support_quantile=0.99 | 0.15 | 39.37 | 9.45 | 28.99 |
| alpha=0.2, support_quantile=0.99 | 0.20 | 39.37 | 9.45 | 28.99 |
| alpha=0.2, support_quantile=0.99 | 0.25 | 39.37 | 9.45 | 28.99 |
| alpha=0.2, support_quantile=0.99 | 0.30 | 39.37 | 9.45 | 28.99 |
| alpha=0.2, support_quantile=0.99 | 0.40 | 39.37 | 9.45 | 28.99 |
| alpha=0.2, support_quantile=0.99 | 0.50 | 39.37 | 9.45 | 28.99 |
| alpha=0.2 | 0.00 | 46.53 | 9.40 | 34.20 |
| pca_components=8 | 0.00 | 56.11 | 6.30 | 46.24 |
| alpha=0.2, support_quantile=0.99 | 0.05 | 63.44 | 15.46 | 46.72 |
| alpha=0.2, support_quantile=0.99 | 0.10 | 63.44 | 15.46 | 46.72 |
| alpha=0.2, support_quantile=0.99 | 0.00 | 75.47 | 19.79 | 53.15 |

## Prospective reference/query split

The prospective pool fits the density ratio on a random half of each target batch and audits only the disjoint other half.

| Scope | Pool | Route | Target images | Coverage | FAR | Escape |
|---|---|---|---:|---:|---:|---:|
| EfficientAD-S | prospective | deterministic | 1428 | 0.00 | 0.00 | 0.00 |
| EfficientAD-S | prospective | randomized | 1428 | 9.59 | 0.47 | 8.98 |
| EfficientAD-S | transductive | deterministic | 2850 | 0.00 | 0.00 | 0.00 |
| EfficientAD-S | transductive | randomized | 2850 | 9.26 | 0.44 | 8.75 |
| PatchCore | prospective | deterministic | 1428 | 0.00 | 0.00 | 0.00 |
| PatchCore | prospective | randomized | 1428 | 21.85 | 0.73 | 21.01 |
| PatchCore | transductive | deterministic | 2850 | 0.00 | 0.00 | 0.00 |
| PatchCore | transductive | randomized | 2850 | 22.11 | 0.87 | 20.47 |
| all | prospective | deterministic | 2856 | 0.00 | 0.00 | 0.00 |
| all | prospective | randomized | 2856 | 15.72 | 0.60 | 14.99 |
| all | transductive | deterministic | 5700 | 0.00 | 0.00 | 0.00 |
| all | transductive | randomized | 5700 | 15.68 | 0.66 | 14.61 |
