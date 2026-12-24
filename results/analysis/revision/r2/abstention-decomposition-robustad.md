# Abstention decomposition of the deterministic compound route

Rule check: 160 run-shift rows, 0 disagreements.

| Detector | Category | Images | Auto | Resolution | of which n<=104 | of which n<=1000 | of which clip-capped | Query at upper clip | ESS gate | ESS blind | Support | Cov. w/o resolution | Cov. w/o support | Cov. w/o ESS | Cov. n=104 | Cov. n=1000 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| EfficientAD-S | metal_parts | 5000 | 0.2% | 93.3% | 2.7% | 31.5% | 29.5% | 83.9% | 48.0% | 28.0% | 39.7% | 30.4% | 0.2% | 6.2% | 0.4% | 1.3% |
| EfficientAD-S | pcb | 4050 | 0.0% | 100.0% | 0.0% | 0.0% | 99.9% | 99.9% | 0.0% | 100.0% | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| EfficientAD-S | piled_bags | 6300 | 0.0% | 100.0% | 0.0% | 0.0% | 99.9% | 99.9% | 0.0% | 100.0% | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| PatchCore | metal_parts | 5000 | 0.0% | 95.8% | 1.1% | 35.2% | 33.0% | 90.9% | 52.0% | 32.0% | 38.9% | 24.1% | 0.0% | 4.2% | 0.0% | 0.4% |
| PatchCore | pcb | 4050 | 0.0% | 100.0% | 0.0% | 0.0% | 99.9% | 99.9% | 0.0% | 100.0% | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| PatchCore | piled_bags | 6300 | 0.0% | 100.0% | 0.0% | 0.0% | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| All | all | 30700 | 0.0% | 98.2% | 0.6% | 10.5% | 78.4% | 95.8% | 16.3% | 77.2% | 80.2% | 8.9% | 0.0% | 1.7% | 0.1% | 0.3% |

Exclusive partition (share of target images):

| Detector | Category | automatic | resolution_only | support_only | ess_only | resolution_support | resolution_ess | ess_support | all_three |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| EfficientAD-S | metal_parts | 0.2% | 30.2% | 0.0% | 6.0% | 21.6% | 23.9% | 0.5% | 17.6% |
| EfficientAD-S | pcb | 0.0% | 0.0% | 0.0% | 0.0% | 100.0% | 0.0% | 0.0% | 0.0% |
| EfficientAD-S | piled_bags | 0.0% | 0.0% | 0.0% | 0.0% | 100.0% | 0.0% | 0.0% | 0.0% |
| PatchCore | metal_parts | 0.0% | 24.1% | 0.0% | 4.2% | 23.9% | 32.9% | 0.0% | 15.0% |
| PatchCore | pcb | 0.0% | 0.0% | 0.0% | 0.0% | 100.0% | 0.0% | 0.0% | 0.0% |
| PatchCore | piled_bags | 0.0% | 0.0% | 0.0% | 0.0% | 100.0% | 0.0% | 0.0% | 0.0% |
| All | all | 0.0% | 8.8% | 0.0% | 1.7% | 74.8% | 9.2% | 0.1% | 5.3% |
