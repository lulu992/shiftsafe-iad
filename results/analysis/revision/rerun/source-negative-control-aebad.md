# Source-condition negative control

Means over seeds (n_min: median of per-run medians). Source test = RobustAD domain 0 / AeBAD-S same; mixed pool includes its anomalies, oracle pool its normals only. Exchangeable null = random half of the non-calibration source-normal images as pseudo-target.

| Detector | Category | Control | Domain AUROC (min-max) | ESS ratio | ESS fail (seeds) | median n_min | finite at n_cal | supported | strict coverage | rand.+gates coverage | rand.+gates escape | ordinary FAR (ungated) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| EfficientAD-S | aebad_s | source test, mixed | 0.809 (0.806-0.811) | 0.28 | 66.7 | 43 | 81.2 | 90.6 | 24.0 | 30.2 | 24.7 | 7.0 |
| EfficientAD-S | aebad_s | source test, oracle-normal | 0.770 (0.763-0.777) | 0.31 | 33.3 | nan | 89.6 | 90.6 | 55.3 | 60.4 | 52.0 | 7.0 |
| EfficientAD-S | aebad_s | source test, prospective | 0.805 (0.796-0.823) | 0.30 | 33.3 | nan | 80.3 | 90.7 | 50.0 | 60.3 | 54.8 | 6.4 |
| EfficientAD-S | aebad_s | exchangeable null | 0.488 (0.454-0.515) | 0.74 | 0.0 | 16 | 100.0 | 96.8 | 96.8 | - | - | - |
| PatchCore | aebad_s | source test, mixed | 0.918 (0.916-0.921) | 0.10 | 100.0 | 188 | 38.0 | 92.2 | 0.0 | 0.0 | 0.0 | 25.2 |
| PatchCore | aebad_s | source test, oracle-normal | 0.833 (0.829-0.839) | 0.16 | 100.0 | nan | 83.2 | 92.2 | 0.0 | 0.0 | 0.0 | 25.2 |
| PatchCore | aebad_s | source test, prospective | 0.915 (0.909-0.919) | 0.10 | 100.0 | nan | 38.6 | 91.9 | 0.0 | 0.0 | 0.0 | 27.8 |
| PatchCore | aebad_s | exchangeable null | 0.495 (0.405-0.561) | 0.79 | 0.0 | 16 | 100.0 | 98.6 | 98.6 | - | - | - |

## Source test condition, extra diagnostics (mixed pool)

| Detector | Category | anomalous share | n_min normal | n_min anomalous | unsupported normal | unsupported anomalous | kNN gate cov. | kNN FAR auto | kNN escape auto | Maha cov. | strict auto / images |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| EfficientAD-S | aebad_s | 66.6 | 20 | 52 | 5.7 | 11.3 | 90.6 | 5.5 | 94.3 | 93.2 | 497 / 2067 |
| PatchCore | aebad_s | 66.6 | 38 | 403 | 9.6 | 7.0 | 92.2 | 22.8 | 58.2 | 95.8 | 0 / 2067 |
