# Matched-Workload Review Controls (Interim)

Named target shifts are macro-averaged within each seed before seeds are summarized. Random and score-margin controls have exactly the same automatic count as the ESS OR local-support gate within every shift and randomization repeat.

| Detector | Category | Variant | Seeds | Auto | Auto normal | Auto anomaly | Population FAR | Defect escape | Selective FAR | Selective miss |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| EfficientAD-S | metal_parts | No review gate | 7, 42, 99, 123, 2026 | 100.00 +/- 0.00 | 100.00 +/- 0.00 | 100.00 +/- 0.00 | 8.88 +/- 2.07 | 89.49 +/- 1.86 | 8.88 +/- 2.07 | 89.49 +/- 1.86 |
| EfficientAD-S | metal_parts | ESS only | 7, 42, 99, 123, 2026 | 60.00 +/- 14.91 | 60.00 +/- 14.91 | 60.00 +/- 14.91 | 3.41 +/- 0.91 | 56.41 +/- 13.91 | 5.65 +/- 0.29 | 94.07 +/- 0.35 |
| EfficientAD-S | metal_parts | Local support only | 7, 42, 99, 123, 2026 | 50.25 +/- 0.00 | 49.86 +/- 0.00 | 50.83 +/- 0.00 | 4.85 +/- 1.47 | 44.15 +/- 1.56 | 12.24 +/- 4.16 | 85.77 +/- 3.61 |
| EfficientAD-S | metal_parts | Random review (matched coverage) | 7, 42, 99, 123, 2026 | 25.33 +/- 14.16 | 25.34 +/- 14.16 | 25.33 +/- 14.16 | 1.51 +/- 0.86 | 23.62 +/- 13.21 | 5.97 +/- 0.57 | 93.26 +/- 0.38 |
| EfficientAD-S | metal_parts | Score-margin review (matched coverage) | 7, 42, 99, 123, 2026 | 25.33 +/- 14.16 | 25.33 +/- 14.16 | 25.34 +/- 14.16 | 1.52 +/- 0.86 | 23.61 +/- 13.20 | 6.00 +/- 0.60 | 93.19 +/- 0.40 |
| EfficientAD-S | metal_parts | ESS OR local support | 7, 42, 99, 123, 2026 | 25.33 +/- 14.16 | 26.67 +/- 14.91 | 23.33 +/- 13.04 | 1.59 +/- 0.91 | 21.71 +/- 12.14 | 5.96 +/- 0.59 | 93.02 +/- 0.45 |
| EfficientAD-S | pcb | No review gate | 7, 42, 99, 123, 2026 | 100.00 +/- 0.00 | 100.00 +/- 0.00 | 100.00 +/- 0.00 | 5.42 +/- 0.05 | 94.59 +/- 0.03 | 5.42 +/- 0.05 | 94.59 +/- 0.03 |
| EfficientAD-S | pcb | ESS only | 7, 42, 99, 123, 2026 | 100.00 +/- 0.00 | 100.00 +/- 0.00 | 100.00 +/- 0.00 | 5.42 +/- 0.05 | 94.59 +/- 0.03 | 5.42 +/- 0.05 | 94.59 +/- 0.03 |
| EfficientAD-S | pcb | Local support only | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | NA | NA |
| EfficientAD-S | pcb | Random review (matched coverage) | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | NA | NA |
| EfficientAD-S | pcb | Score-margin review (matched coverage) | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | NA | NA |
| EfficientAD-S | pcb | ESS OR local support | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | NA | NA |
| EfficientAD-S | piled_bags | No review gate | 7, 42, 99, 123, 2026 | 100.00 +/- 0.00 | 100.00 +/- 0.00 | 100.00 +/- 0.00 | 5.46 +/- 0.04 | 94.57 +/- 0.05 | 5.46 +/- 0.04 | 94.57 +/- 0.05 |
| EfficientAD-S | piled_bags | ESS only | 7, 42, 99, 123, 2026 | 100.00 +/- 0.00 | 100.00 +/- 0.00 | 100.00 +/- 0.00 | 5.46 +/- 0.04 | 94.57 +/- 0.05 | 5.46 +/- 0.04 | 94.57 +/- 0.05 |
| EfficientAD-S | piled_bags | Local support only | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | NA | NA |
| EfficientAD-S | piled_bags | Random review (matched coverage) | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | NA | NA |
| EfficientAD-S | piled_bags | Score-margin review (matched coverage) | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | NA | NA |
| EfficientAD-S | piled_bags | ESS OR local support | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | NA | NA |
| PatchCore | metal_parts | No review gate | 7, 42, 99, 123, 2026 | 100.00 +/- 0.00 | 100.00 +/- 0.00 | 100.00 +/- 0.00 | 5.11 +/- 0.79 | 91.37 +/- 1.05 | 5.11 +/- 0.79 | 91.37 +/- 1.05 |
| PatchCore | metal_parts | ESS only | 7, 42, 99, 123, 2026 | 56.67 +/- 9.13 | 56.67 +/- 9.13 | 56.67 +/- 9.13 | 2.53 +/- 0.20 | 53.69 +/- 8.70 | 4.51 +/- 0.44 | 94.73 +/- 0.09 |
| PatchCore | metal_parts | Local support only | 7, 42, 99, 123, 2026 | 50.92 +/- 0.00 | 51.53 +/- 0.00 | 50.00 +/- 0.00 | 1.96 +/- 0.73 | 44.70 +/- 0.81 | 4.57 +/- 1.88 | 88.55 +/- 1.89 |
| PatchCore | metal_parts | Random review (matched coverage) | 7, 42, 99, 123, 2026 | 20.07 +/- 8.99 | 20.06 +/- 9.00 | 20.07 +/- 8.98 | 0.60 +/- 0.22 | 19.06 +/- 8.57 | 3.17 +/- 0.54 | 94.85 +/- 0.26 |
| PatchCore | metal_parts | Score-margin review (matched coverage) | 7, 42, 99, 123, 2026 | 20.07 +/- 8.99 | 20.11 +/- 9.03 | 20.00 +/- 8.94 | 0.57 +/- 0.22 | 18.98 +/- 8.52 | 2.94 +/- 0.53 | 94.85 +/- 0.22 |
| PatchCore | metal_parts | ESS OR local support | 7, 42, 99, 123, 2026 | 20.07 +/- 8.99 | 20.97 +/- 9.13 | 18.71 +/- 8.79 | 0.59 +/- 0.22 | 17.77 +/- 8.38 | 2.95 +/- 0.46 | 94.92 +/- 0.24 |
| PatchCore | pcb | No review gate | 7, 42, 99, 123, 2026 | 100.00 +/- 0.00 | 100.00 +/- 0.00 | 100.00 +/- 0.00 | 5.42 +/- 0.04 | 94.59 +/- 0.03 | 5.42 +/- 0.04 | 94.59 +/- 0.03 |
| PatchCore | pcb | ESS only | 7, 42, 99, 123, 2026 | 100.00 +/- 0.00 | 100.00 +/- 0.00 | 100.00 +/- 0.00 | 5.42 +/- 0.04 | 94.59 +/- 0.03 | 5.42 +/- 0.04 | 94.59 +/- 0.03 |
| PatchCore | pcb | Local support only | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | NA | NA |
| PatchCore | pcb | Random review (matched coverage) | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | NA | NA |
| PatchCore | pcb | Score-margin review (matched coverage) | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | NA | NA |
| PatchCore | pcb | ESS OR local support | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | NA | NA |
| PatchCore | piled_bags | No review gate | 7, 42, 99, 123, 2026 | 100.00 +/- 0.00 | 100.00 +/- 0.00 | 100.00 +/- 0.00 | 5.46 +/- 0.05 | 94.57 +/- 0.05 | 5.46 +/- 0.05 | 94.57 +/- 0.05 |
| PatchCore | piled_bags | ESS only | 7, 42, 99, 123, 2026 | 100.00 +/- 0.00 | 100.00 +/- 0.00 | 100.00 +/- 0.00 | 5.46 +/- 0.05 | 94.57 +/- 0.05 | 5.46 +/- 0.05 | 94.57 +/- 0.05 |
| PatchCore | piled_bags | Local support only | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | NA | NA |
| PatchCore | piled_bags | Random review (matched coverage) | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | NA | NA |
| PatchCore | piled_bags | Score-margin review (matched coverage) | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | NA | NA |
| PatchCore | piled_bags | ESS OR local support | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | NA | NA |

A lower population error at lower class-conditional automatic coverage is a triage effect, not an accuracy gain. Selective rates and class-conditional coverage must be interpreted together.
