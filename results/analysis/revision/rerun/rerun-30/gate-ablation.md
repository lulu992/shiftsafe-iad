# Progressive Gate Ablation (Interim)

Target shifts are macro-averaged within each seed before seeds are summarized. Randomized rows first average 256 Monte Carlo draws within each shift. Values are percentages; `+/-` is sample standard deviation across seeds when at least two seeds are available.

| Detector | Category | Variant | Seeds | Auto coverage | FAR | Miss |
|---|---|---|---:|---:|---:|---:|
| EfficientAD-S | metal_parts | Deterministic: matched resolution | 7, 42, 99, 123, 2026 | 5.62 +/- 0.89 | 2.06 +/- 1.13 | 0.92 +/- 0.48 |
| EfficientAD-S | metal_parts | Deterministic: + local support | 7, 42, 99, 123, 2026 | 5.18 +/- 0.83 | 1.78 +/- 0.96 | 0.92 +/- 0.48 |
| EfficientAD-S | metal_parts | Deterministic: + global ESS | 7, 42, 99, 123, 2026 | 0.20 +/- 0.13 | 0.06 +/- 0.08 | 0.00 +/- 0.00 |
| EfficientAD-S | metal_parts | Randomized: no support/ESS gate | 7, 42, 99, 123, 2026 | 100.00 +/- 0.00 | 8.88 +/- 2.07 | 89.49 +/- 1.86 |
| EfficientAD-S | metal_parts | Randomized: + support/ESS | 7, 42, 99, 123, 2026 | 25.33 +/- 14.16 | 1.59 +/- 0.91 | 21.71 +/- 12.14 |
| EfficientAD-S | pcb | Deterministic: matched resolution | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 |
| EfficientAD-S | pcb | Deterministic: + local support | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 |
| EfficientAD-S | pcb | Deterministic: + global ESS | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 |
| EfficientAD-S | pcb | Randomized: no support/ESS gate | 7, 42, 99, 123, 2026 | 100.00 +/- 0.00 | 5.42 +/- 0.05 | 94.59 +/- 0.03 |
| EfficientAD-S | pcb | Randomized: + support/ESS | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 |
| EfficientAD-S | piled_bags | Deterministic: matched resolution | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 |
| EfficientAD-S | piled_bags | Deterministic: + local support | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 |
| EfficientAD-S | piled_bags | Deterministic: + global ESS | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 |
| EfficientAD-S | piled_bags | Randomized: no support/ESS gate | 7, 42, 99, 123, 2026 | 100.00 +/- 0.00 | 5.46 +/- 0.04 | 94.57 +/- 0.05 |
| EfficientAD-S | piled_bags | Randomized: + support/ESS | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 |
| PatchCore | metal_parts | Deterministic: matched resolution | 7, 42, 99, 123, 2026 | 3.48 +/- 0.62 | 0.61 +/- 0.38 | 0.79 +/- 0.43 |
| PatchCore | metal_parts | Deterministic: + local support | 7, 42, 99, 123, 2026 | 3.47 +/- 0.59 | 0.58 +/- 0.40 | 0.79 +/- 0.43 |
| PatchCore | metal_parts | Deterministic: + global ESS | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 |
| PatchCore | metal_parts | Randomized: no support/ESS gate | 7, 42, 99, 123, 2026 | 100.00 +/- 0.00 | 5.11 +/- 0.79 | 91.37 +/- 1.05 |
| PatchCore | metal_parts | Randomized: + support/ESS | 7, 42, 99, 123, 2026 | 20.07 +/- 8.99 | 0.59 +/- 0.22 | 17.77 +/- 8.38 |
| PatchCore | pcb | Deterministic: matched resolution | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 |
| PatchCore | pcb | Deterministic: + local support | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 |
| PatchCore | pcb | Deterministic: + global ESS | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 |
| PatchCore | pcb | Randomized: no support/ESS gate | 7, 42, 99, 123, 2026 | 100.00 +/- 0.00 | 5.42 +/- 0.04 | 94.59 +/- 0.03 |
| PatchCore | pcb | Randomized: + support/ESS | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 |
| PatchCore | piled_bags | Deterministic: matched resolution | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 |
| PatchCore | piled_bags | Deterministic: + local support | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 |
| PatchCore | piled_bags | Deterministic: + global ESS | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 |
| PatchCore | piled_bags | Randomized: no support/ESS gate | 7, 42, 99, 123, 2026 | 100.00 +/- 0.00 | 5.46 +/- 0.05 | 94.57 +/- 0.05 |
| PatchCore | piled_bags | Randomized: + support/ESS | 7, 42, 99, 123, 2026 | 0.00 +/- 0.00 | 0.00 +/- 0.00 | 0.00 +/- 0.00 |

Zero FAR or miss at zero automatic coverage is a full-review failure, not a successful zero-error operating point.
