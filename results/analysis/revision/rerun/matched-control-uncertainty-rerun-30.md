# Gate Minus Workload-Matched Controls

Differences are the randomized ESS/support route minus the matched control at the identical automatic count, in percentage points (negative favours the gate). Point estimates macro-average target shifts within seed, then seeds. Intervals: 10,000-replicate hierarchical percentile bootstrap (seeds, then shifts within seed); descriptive with 5 seeds.

| Detector | Category | Control | Auto coverage (%) | Escape: gate / control (%) | Δ escape (pp) [95% CI] | Δ FAR (pp) [95% CI] | Cells gate lower / equal / higher |
|---|---|---|---:|---:|---:|---:|---:|
| EfficientAD-S | Metal parts | Random review | 25.3 | 21.71 / 23.62 | -1.91 [-3.36, -0.64] | 0.08 [0.02, 0.14] | 8 / 22 / 0 |
| EfficientAD-S | Metal parts | Score-margin review | 25.3 | 21.71 / 23.61 | -1.90 [-3.32, -0.64] | 0.07 [0.02, 0.12] | 8 / 22 / 0 |
| PatchCore | Metal parts | Random review | 20.1 | 17.77 / 19.06 | -1.29 [-2.27, -0.45] | -0.01 [-0.02, 0.00] | 7 / 23 / 0 |
| PatchCore | Metal parts | Score-margin review | 20.1 | 17.77 / 18.98 | -1.21 [-2.15, -0.44] | 0.03 [0.01, 0.05] | 7 / 23 / 0 |

Groups with zero automatic coverage (PCB, piled bags) are omitted: the gate and both controls review every image there, so every difference is zero.
