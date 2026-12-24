# Label-free feasibility check vs realised coverage

160 target run-shift pairs.

| median n_min bin | pairs | images | pairs with domain AUROC >= 0.99 | resolution-mask coverage | strict automatic | randomized+gates coverage |
|---|---:|---:|---:|---:|---:|---:|
| n_min <= 36 (available) | 0 | 0 | 0 | - | 0 | - |
| 37-1,000 | 17 | 3400 | 0 | 13.59 | 0 | 0.00 |
| 1,001-7,599 | 18 | 3600 | 15 | 2.28 | 10 | 51.56 |
| >= 7,600 (clip cap) | 125 | 23700 | 125 | 0.01 | 2 | 3.66 |

Spearman: spearman_domain_auc_vs_n_min = 0.948, spearman_n_min_vs_resolution_coverage = -0.885, spearman_n_min_vs_randomized_gated_coverage = -0.269, spearman_domain_auc_vs_resolution_coverage = -0.949

Pairs with strict automatic decisions:

- efficientad-s-baseline-metal_parts-seed123-v20-qtrain shift 2: 2 auto, median n_min 5452, domain AUROC 0.998, predicted finite share 1.0%
- efficientad-s-baseline-metal_parts-seed123-v20-qtrain shift 3: 1 auto, median n_min 7400, domain AUROC 0.998, predicted finite share 0.5%
- efficientad-s-baseline-metal_parts-seed2026-v20-qtrain shift 2: 2 auto, median n_min 5991, domain AUROC 0.996, predicted finite share 1.0%
- efficientad-s-baseline-metal_parts-seed2026-v20-qtrain shift 3: 1 auto, median n_min 7600, domain AUROC 1.000, predicted finite share 0.5%
- efficientad-s-baseline-metal_parts-seed42-v20-qtrain shift 2: 1 auto, median n_min 6298, domain AUROC 0.997, predicted finite share 0.5%
- efficientad-s-baseline-metal_parts-seed42-v20-qtrain shift 3: 1 auto, median n_min 7600, domain AUROC 1.000, predicted finite share 0.5%
- efficientad-s-baseline-metal_parts-seed7-v20-qtrain shift 2: 3 auto, median n_min 4402, domain AUROC 0.997, predicted finite share 1.5%
- efficientad-s-baseline-metal_parts-seed7-v20-qtrain shift 3: 1 auto, median n_min 7250, domain AUROC 0.999, predicted finite share 0.5%

# Conditional-on-automatic errors (pooled over seeds and target shifts)

| Detector | Category | Rule | auto normals | auto anomalies | FAR among auto normals | escape among auto anomalies |
|---|---|---|---:|---:|---:|---:|
| EfficientAD-S | metal_parts | ordinary_conformal_matched_resolution | 249.0 | 88.0 | 22.9 | 31.8 |
| EfficientAD-S | metal_parts | weighted_conformal_ess_support_gate | 7.0 | 5.0 | 28.6 | 0.0 |
| EfficientAD-S | metal_parts | weighted_conformal_matched_resolution | 249.0 | 88.0 | 29.7 | 25.0 |
| EfficientAD-S | metal_parts | weighted_conformal_randomized_monte_carlo | 3000.0 | 2000.0 | 9.6 | 88.5 |
| EfficientAD-S | metal_parts | weighted_randomized_matched_ess_support | 960.0 | 560.0 | 6.0 | 93.0 |
| EfficientAD-S | pcb | ordinary_conformal_matched_resolution | 0.0 | 0.0 | - | - |
| EfficientAD-S | pcb | weighted_conformal_ess_support_gate | 0.0 | 0.0 | - | - |
| EfficientAD-S | pcb | weighted_conformal_matched_resolution | 0.0 | 0.0 | - | - |
| EfficientAD-S | pcb | weighted_conformal_randomized_monte_carlo | 2400.0 | 1650.0 | 5.4 | 94.6 |
| EfficientAD-S | pcb | weighted_randomized_matched_ess_support | 0.0 | 0.0 | - | - |
| EfficientAD-S | piled_bags | ordinary_conformal_matched_resolution | 0.0 | 0.0 | - | - |
| EfficientAD-S | piled_bags | weighted_conformal_ess_support_gate | 0.0 | 0.0 | - | - |
| EfficientAD-S | piled_bags | weighted_conformal_matched_resolution | 0.0 | 0.0 | - | - |
| EfficientAD-S | piled_bags | weighted_conformal_randomized_monte_carlo | 3600.0 | 2700.0 | 5.5 | 94.6 |
| EfficientAD-S | piled_bags | weighted_randomized_matched_ess_support | 0.0 | 0.0 | - | - |
| PatchCore | metal_parts | ordinary_conformal_matched_resolution | 154.0 | 55.0 | 2.6 | 50.9 |
| PatchCore | metal_parts | weighted_conformal_ess_support_gate | 0.0 | 0.0 | - | - |
| PatchCore | metal_parts | weighted_conformal_matched_resolution | 154.0 | 55.0 | 14.3 | 34.5 |
| PatchCore | metal_parts | weighted_conformal_randomized_monte_carlo | 3000.0 | 2000.0 | 5.0 | 90.7 |
| PatchCore | metal_parts | weighted_randomized_matched_ess_support | 755.0 | 449.0 | 2.8 | 95.0 |
| PatchCore | pcb | ordinary_conformal_matched_resolution | 0.0 | 0.0 | - | - |
| PatchCore | pcb | weighted_conformal_ess_support_gate | 0.0 | 0.0 | - | - |
| PatchCore | pcb | weighted_conformal_matched_resolution | 0.0 | 0.0 | - | - |
| PatchCore | pcb | weighted_conformal_randomized_monte_carlo | 2400.0 | 1650.0 | 5.4 | 94.6 |
| PatchCore | pcb | weighted_randomized_matched_ess_support | 0.0 | 0.0 | - | - |
| PatchCore | piled_bags | ordinary_conformal_matched_resolution | 0.0 | 0.0 | - | - |
| PatchCore | piled_bags | weighted_conformal_ess_support_gate | 0.0 | 0.0 | - | - |
| PatchCore | piled_bags | weighted_conformal_matched_resolution | 0.0 | 0.0 | - | - |
| PatchCore | piled_bags | weighted_conformal_randomized_monte_carlo | 3600.0 | 2700.0 | 5.5 | 94.6 |
| PatchCore | piled_bags | weighted_randomized_matched_ess_support | 0.0 | 0.0 | - | - |
