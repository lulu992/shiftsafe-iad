# Label-free feasibility check vs realised coverage

18 target run-shift pairs.

| median n_min bin | pairs | images | pairs with domain AUROC >= 0.99 | resolution-mask coverage | strict automatic | randomized+gates coverage |
|---|---:|---:|---:|---:|---:|---:|
| n_min <= 36 (available) | 0 | 0 | 0 | - | 0 | - |
| 37-1,000 | 3 | 1116 | 0 | 29.39 | 0 | 0.00 |
| 1,001-7,599 | 4 | 1421 | 1 | 4.01 | 0 | 10.20 |
| >= 7,600 (clip cap) | 11 | 3163 | 11 | 0.09 | 0 | 23.68 |

Spearman: spearman_domain_auc_vs_n_min = 0.821, spearman_n_min_vs_resolution_coverage = -0.836, spearman_n_min_vs_randomized_gated_coverage = 0.534, spearman_domain_auc_vs_resolution_coverage = -0.986

Pairs with strict automatic decisions:


# Conditional-on-automatic errors (pooled over seeds and target shifts)

| Detector | Category | Rule | auto normals | auto anomalies | FAR among auto normals | escape among auto anomalies |
|---|---|---|---:|---:|---:|---:|
| EfficientAD-S | aebad_s | ordinary_conformal_matched_resolution | 119.0 | 212.0 | 16.0 | 84.9 |
| EfficientAD-S | aebad_s | weighted_conformal_ess_support_gate | 0.0 | 0.0 | - | - |
| EfficientAD-S | aebad_s | weighted_conformal_matched_resolution | 119.0 | 212.0 | 19.3 | 77.4 |
| EfficientAD-S | aebad_s | weighted_conformal_randomized_monte_carlo | 780.0 | 2070.0 | 8.7 | 90.4 |
| EfficientAD-S | aebad_s | weighted_randomized_matched_ess_support | 72.0 | 192.0 | 4.8 | 94.3 |
| PatchCore | aebad_s | ordinary_conformal_matched_resolution | 39.0 | 18.0 | 51.3 | 38.9 |
| PatchCore | aebad_s | weighted_conformal_ess_support_gate | 0.0 | 0.0 | - | - |
| PatchCore | aebad_s | weighted_conformal_matched_resolution | 39.0 | 18.0 | 30.8 | 72.2 |
| PatchCore | aebad_s | weighted_conformal_randomized_monte_carlo | 780.0 | 2070.0 | 6.2 | 93.7 |
| PatchCore | aebad_s | weighted_randomized_matched_ess_support | 183.0 | 447.0 | 3.7 | 94.8 |
