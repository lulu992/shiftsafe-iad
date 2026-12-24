# AeBAD-S PatchCore protocol check (re-review item 9)

Seed 42, NVIDIA A100 80GB PCIe, Anomalib 2.4.2. Image AUROC (%) in Anomalib's post-processed score space; PatchCore settings as in `run_patchcore_baseline.py`. Audit configuration = `split80_256`.

| Variant | Train images | Centre crop | Same | Background | Illumination | View | Mean changed |
|---|---:|---|---:|---:|---:|---:|---:|
| `split80_256` | 417 | none | 66.12 | 70.92 | 64.55 | 63.02 | 66.16 |
| `full_256` | 521 | none | 66.62 | 72.51 | 65.43 | 62.41 | 66.78 |
| `split80_256crop224` | 417 | 224 | 66.15 | 70.11 | 66.06 | 64.76 | 66.98 |
| `full_256crop224` | 521 | 224 | 67.08 | 70.36 | 66.92 | 63.20 | 66.83 |

same: range 66.12-67.08 across the four variants; benchmark paper reports 75.2; remaining gap 8.12-9.08 points.

illumination: range 64.55-66.92 across the four variants; benchmark paper reports 74.6; remaining gap 7.68-10.05 points.
