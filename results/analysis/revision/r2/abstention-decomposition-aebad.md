# Abstention decomposition of the deterministic compound route

Rule check: 18 run-shift rows, 0 disagreements.

| Detector | Category | Images | Auto | Resolution | of which n<=104 | of which n<=1000 | of which clip-capped | Query at upper clip | ESS gate | ESS blind | Support | Cov. w/o resolution | Cov. w/o support | Cov. w/o ESS | Cov. n=104 | Cov. n=1000 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| EfficientAD-S | aebad_s | 2850 | 0.0% | 88.4% | 0.0% | 31.3% | 68.3% | 81.1% | 39.2% | 60.8% | 57.1% | 9.3% | 0.1% | 11.2% | 0.0% | 0.0% |
| PatchCore | aebad_s | 2850 | 0.0% | 98.0% | 0.0% | 1.8% | 51.1% | 95.5% | 39.2% | 50.1% | 53.5% | 22.1% | 0.0% | 1.3% | 0.0% | 0.0% |
| All | all | 5700 | 0.0% | 93.2% | 0.0% | 15.8% | 59.2% | 88.3% | 39.2% | 55.5% | 55.3% | 15.7% | 0.1% | 6.2% | 0.0% | 0.0% |

Exclusive partition (share of target images):

| Detector | Category | automatic | resolution_only | support_only | ess_only | resolution_support | resolution_ess | ess_support | all_three |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| EfficientAD-S | aebad_s | 0.0% | 9.3% | 0.1% | 11.2% | 51.5% | 22.5% | 0.4% | 5.1% |
| PatchCore | aebad_s | 0.0% | 22.1% | 0.0% | 1.3% | 38.7% | 23.1% | 0.7% | 14.1% |
| All | all | 0.0% | 15.7% | 0.1% | 6.2% | 45.1% | 22.8% | 0.5% | 9.6% |
