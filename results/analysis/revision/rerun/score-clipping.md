# Score-Space Clipping Audit

Clip bounds use the exported raw source score range as a proxy for Anomalib's validation statistics (not stored in the checkpoints), with the least favourable threshold t; shares are diagnostic, not exact.

| Detector | Target shift-runs | Mean reported - raw AUROC (pp) | Shift-runs with all targets beyond the clip-to-1 bound | Reported AUROC exactly 0.5 | Mean share beyond the clip-to-1 bound |
|---|---:|---:|---:|---:|---:|
| EfficientAD-S | 89 | -0.11 | 58 | 4 | 85.6% |
| PatchCore | 89 | -0.00 | 14 | 1 | 43.5% |

## Target shift-runs whose reported AUROC is within 1e-6 of 0.5 or moves by more than 10 pp

| Run | Shift | Reported | Raw | Reported - raw (pp) | Above source max | Beyond clip-to-1 bound |
|---|---:|---:|---:|---:|---:|---:|
| efficientad-s-baseline-metal_parts-seed123-v20-qtrain | 5 | 0.5000 | 0.2567 | +24.3 | 100.0% | 100.0% |
| efficientad-s-baseline-metal_parts-seed2026-v20-qtrain | 3 | 0.7424 | 0.8674 | -12.5 | 69.0% | 39.5% |
| efficientad-s-baseline-metal_parts-seed2026-v20-qtrain | 5 | 0.5000 | 0.2596 | +24.0 | 100.0% | 100.0% |
| efficientad-s-baseline-metal_parts-seed42-v20-qtrain | 5 | 0.5000 | 0.2563 | +24.4 | 100.0% | 100.0% |
| efficientad-s-baseline-metal_parts-seed7-v20-qtrain | 5 | 0.4875 | 0.2592 | +22.8 | 100.0% | 100.0% |
| efficientad-s-baseline-metal_parts-seed99-v20-qtrain | 5 | 0.5000 | 0.2571 | +24.3 | 100.0% | 100.0% |
| patchcore-metal_parts-seed7-v20 | 6 | 0.5000 | 0.5000 | +0.0 | 100.0% | 100.0% |
| efficientad-s-baseline-aebad_s-seed123-v20-qtrain | 1 | 0.2941 | 0.4652 | -17.1 | 79.3% | 77.7% |
| efficientad-s-baseline-aebad_s-seed2026-v20-qtrain | 1 | 0.3121 | 0.4643 | -15.2 | 100.0% | 99.3% |
| efficientad-s-baseline-aebad_s-seed42-v20-qtrain | 1 | 0.3150 | 0.4635 | -14.9 | 100.0% | 99.0% |
