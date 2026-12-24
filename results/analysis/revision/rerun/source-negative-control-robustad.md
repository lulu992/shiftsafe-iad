# Source-condition negative control

Means over seeds (n_min: median of per-run medians). Source test = RobustAD domain 0 / AeBAD-S same; mixed pool includes its anomalies, oracle pool its normals only. Exchangeable null = random half of the non-calibration source-normal images as pseudo-target.

| Detector | Category | Control | Domain AUROC (min-max) | ESS ratio | ESS fail (seeds) | median n_min | finite at n_cal | supported | strict coverage | rand.+gates coverage | rand.+gates escape | ordinary FAR (ungated) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| EfficientAD-S | metal_parts | source test, mixed | 0.834 (0.826-0.840) | 0.21 | 80.0 | 58 | 40.0 | 97.7 | 8.2 | 19.5 | 12.9 | 7.5 |
| EfficientAD-S | metal_parts | source test, oracle-normal | 0.852 (0.840-0.867) | 0.17 | 100.0 | nan | 45.5 | 97.7 | 0.0 | 0.0 | 0.0 | 7.5 |
| EfficientAD-S | metal_parts | source test, prospective | 0.820 (0.792-0.843) | 0.19 | 100.0 | nan | 44.9 | 96.7 | 0.0 | 0.0 | 0.0 | 9.1 |
| EfficientAD-S | metal_parts | exchangeable null | 0.509 (0.447-0.583) | 0.38 | 40.0 | 12 | 85.0 | 93.3 | 45.3 | - | - | - |
| EfficientAD-S | pcb | source test, mixed | 0.936 (0.924-0.943) | 0.11 | 100.0 | 306 | 20.0 | 48.7 | 0.0 | 0.0 | 0.0 | 2.3 |
| EfficientAD-S | pcb | source test, oracle-normal | 0.907 (0.895-0.915) | 0.12 | 100.0 | nan | 30.5 | 48.7 | 0.0 | 0.0 | 0.0 | 2.3 |
| EfficientAD-S | pcb | source test, prospective | 0.929 (0.910-0.942) | 0.11 | 100.0 | nan | 26.0 | 49.9 | 0.0 | 0.0 | 0.0 | 1.3 |
| EfficientAD-S | pcb | exchangeable null | 0.501 (0.429-0.567) | 0.33 | 60.0 | 9 | 90.6 | 95.6 | 34.2 | - | - | - |
| EfficientAD-S | piled_bags | source test, mixed | 0.998 (0.998-0.999) | 0.44 | 60.0 | 3827 | 0.3 | 0.0 | 0.0 | 0.0 | 0.0 | 5.7 |
| EfficientAD-S | piled_bags | source test, oracle-normal | 1.000 (0.999-1.000) | 0.46 | 60.0 | nan | 36.0 | 0.0 | 0.0 | 0.0 | 0.0 | 5.7 |
| EfficientAD-S | piled_bags | source test, prospective | 0.998 (0.997-0.999) | 0.38 | 60.0 | nan | 0.4 | 0.0 | 0.0 | 0.0 | 0.0 | 4.2 |
| EfficientAD-S | piled_bags | exchangeable null | 0.496 (0.438-0.551) | 0.34 | 40.0 | 10 | 88.1 | 92.5 | 49.4 | - | - | - |
| PatchCore | metal_parts | source test, mixed | 0.865 (0.857-0.871) | 0.14 | 100.0 | 57 | 41.5 | 100.0 | 0.0 | 0.0 | 0.0 | 8.5 |
| PatchCore | metal_parts | source test, oracle-normal | 0.865 (0.844-0.876) | 0.14 | 100.0 | nan | 52.7 | 100.0 | 0.0 | 0.0 | 0.0 | 8.5 |
| PatchCore | metal_parts | source test, prospective | 0.837 (0.820-0.845) | 0.13 | 100.0 | nan | 49.6 | 100.0 | 0.0 | 0.0 | 0.0 | 7.8 |
| PatchCore | metal_parts | exchangeable null | 0.523 (0.441-0.610) | 0.44 | 40.0 | 13 | 86.9 | 100.0 | 52.5 | - | - | - |
| PatchCore | pcb | source test, mixed | 0.951 (0.942-0.955) | 0.10 | 100.0 | 252 | 15.0 | 60.0 | 0.0 | 0.0 | 0.0 | 3.3 |
| PatchCore | pcb | source test, oracle-normal | 0.923 (0.918-0.926) | 0.11 | 100.0 | nan | 41.2 | 60.0 | 0.0 | 0.0 | 0.0 | 3.3 |
| PatchCore | pcb | source test, prospective | 0.934 (0.922-0.954) | 0.09 | 100.0 | nan | 19.8 | 60.0 | 0.0 | 0.0 | 0.0 | 2.7 |
| PatchCore | pcb | exchangeable null | 0.520 (0.399-0.582) | 0.42 | 20.0 | 11 | 86.9 | 100.0 | 68.6 | - | - | - |
| PatchCore | piled_bags | source test, mixed | 1.000 (1.000-1.000) | 0.63 | 40.0 | 6959 | 0.5 | 62.1 | 0.3 | 37.2 | 1.5 | 29.0 |
| PatchCore | piled_bags | source test, oracle-normal | 1.000 (1.000-1.000) | 0.58 | 40.0 | nan | 29.2 | 62.1 | 0.3 | 37.2 | 1.5 | 29.0 |
| PatchCore | piled_bags | source test, prospective | 1.000 (1.000-1.000) | 0.58 | 40.0 | nan | 0.2 | 63.1 | 0.0 | 37.1 | 2.2 | 26.7 |
| PatchCore | piled_bags | exchangeable null | 0.509 (0.413-0.604) | 0.39 | 40.0 | 12 | 86.9 | 97.8 | 51.4 | - | - | - |

## Source test condition, extra diagnostics (mixed pool)

| Detector | Category | anomalous share | n_min normal | n_min anomalous | unsupported normal | unsupported anomalous | kNN gate cov. | kNN FAR auto | kNN escape auto | Maha cov. | strict auto / images |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| EfficientAD-S | metal_parts | 29.8 | 44 | 94 | 0.0 | 7.8 | 97.7 | 7.5 | 43.8 | 95.9 | 70 / 855 |
| EfficientAD-S | pcb | 38.5 | 104 | 306 | 20.8 | 100.0 | 48.7 | 2.1 | - | 52.3 | 0 / 975 |
| EfficientAD-S | piled_bags | 38.5 | 3827 | 3827 | 100.0 | 100.0 | 0.0 | - | - | 0.0 | 0 / 975 |
| PatchCore | metal_parts | 29.8 | 42 | 116 | 0.0 | 0.0 | 100.0 | 8.5 | 35.7 | 100.0 | 0 / 855 |
| PatchCore | pcb | 38.5 | 252 | 252 | 2.5 | 100.0 | 60.0 | 2.9 | - | 60.5 | 0 / 975 |
| PatchCore | piled_bags | 38.5 | 6959 | 6959 | 1.7 | 96.0 | 62.1 | 28.6 | 0.0 | 53.3 | 3 / 975 |
