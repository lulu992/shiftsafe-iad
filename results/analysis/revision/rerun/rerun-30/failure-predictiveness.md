# Failure-Predictiveness Audit (Interim)

Spearman correlations use named target shifts as rows. Intervals resample detector runs as clusters and are descriptive because the current run matrix is incomplete. Detector degradation and ungated calibration error are separate outcomes; neither is inferred from the other.

| Scope | Predictor | Outcome | Shift rows | Run clusters | rho [95% cluster bootstrap CI] |
|---|---|---|---:|---:|---:|
| all | ess_ratio | target_image_auroc | 160 | 30 | -0.258 [-0.476, -0.012] |
| all | ess_ratio | ungated_population_far | 160 | 30 | -0.165 [-0.430, 0.097] |
| all | ess_ratio | ungated_defect_escape | 160 | 30 | 0.427 [0.216, 0.598] |
| all | ess_ratio | ungated_balanced_error_exposure | 160 | 30 | 0.617 [0.388, 0.762] |
| all | unsupported_rate | target_image_auroc | 160 | 30 | -0.379 [-0.576, -0.150] |
| all | unsupported_rate | ungated_population_far | 160 | 30 | 0.045 [-0.207, 0.276] |
| all | unsupported_rate | ungated_defect_escape | 160 | 30 | 0.343 [0.116, 0.537] |
| all | unsupported_rate | ungated_balanced_error_exposure | 160 | 30 | 0.669 [0.482, 0.770] |
| all | domain_auc | target_image_auroc | 160 | 30 | -0.244 [-0.414, -0.068] |
| all | domain_auc | ungated_population_far | 160 | 30 | -0.179 [-0.388, 0.049] |
| all | domain_auc | ungated_defect_escape | 160 | 30 | 0.559 [0.360, 0.703] |
| all | domain_auc | ungated_balanced_error_exposure | 160 | 30 | 0.634 [0.435, 0.763] |
| all | weighted_resolution_failure_rate | target_image_auroc | 160 | 30 | -0.180 [-0.331, -0.031] |
| all | weighted_resolution_failure_rate | ungated_population_far | 160 | 30 | -0.265 [-0.447, -0.055] |
| all | weighted_resolution_failure_rate | ungated_defect_escape | 160 | 30 | 0.627 [0.449, 0.750] |
| all | weighted_resolution_failure_rate | ungated_balanced_error_exposure | 160 | 30 | 0.584 [0.390, 0.714] |
| EfficientAD-S | ess_ratio | target_image_auroc | 80 | 15 | 0.044 [-0.132, 0.194] |
| EfficientAD-S | ess_ratio | ungated_population_far | 80 | 15 | -0.520 [-0.732, -0.217] |
| EfficientAD-S | ess_ratio | ungated_defect_escape | 80 | 15 | 0.611 [0.261, 0.783] |
| EfficientAD-S | ess_ratio | ungated_balanced_error_exposure | 80 | 15 | 0.498 [0.125, 0.721] |
| EfficientAD-S | unsupported_rate | target_image_auroc | 80 | 15 | -0.160 [-0.364, 0.004] |
| EfficientAD-S | unsupported_rate | ungated_population_far | 80 | 15 | -0.291 [-0.477, -0.073] |
| EfficientAD-S | unsupported_rate | ungated_defect_escape | 80 | 15 | 0.667 [0.464, 0.724] |
| EfficientAD-S | unsupported_rate | ungated_balanced_error_exposure | 80 | 15 | 0.602 [0.280, 0.766] |
| EfficientAD-S | domain_auc | target_image_auroc | 80 | 15 | -0.076 [-0.210, 0.055] |
| EfficientAD-S | domain_auc | ungated_population_far | 80 | 15 | -0.413 [-0.634, -0.123] |
| EfficientAD-S | domain_auc | ungated_defect_escape | 80 | 15 | 0.717 [0.476, 0.847] |
| EfficientAD-S | domain_auc | ungated_balanced_error_exposure | 80 | 15 | 0.626 [0.285, 0.837] |
| EfficientAD-S | weighted_resolution_failure_rate | target_image_auroc | 80 | 15 | -0.078 [-0.212, 0.052] |
| EfficientAD-S | weighted_resolution_failure_rate | ungated_population_far | 80 | 15 | -0.415 [-0.623, -0.141] |
| EfficientAD-S | weighted_resolution_failure_rate | ungated_defect_escape | 80 | 15 | 0.719 [0.478, 0.849] |
| EfficientAD-S | weighted_resolution_failure_rate | ungated_balanced_error_exposure | 80 | 15 | 0.628 [0.284, 0.836] |
| PatchCore | ess_ratio | target_image_auroc | 80 | 15 | -0.538 [-0.679, -0.330] |
| PatchCore | ess_ratio | ungated_population_far | 80 | 15 | 0.193 [-0.043, 0.310] |
| PatchCore | ess_ratio | ungated_defect_escape | 80 | 15 | 0.244 [0.068, 0.414] |
| PatchCore | ess_ratio | ungated_balanced_error_exposure | 80 | 15 | 0.740 [0.498, 0.860] |
| PatchCore | unsupported_rate | target_image_auroc | 80 | 15 | -0.592 [-0.748, -0.363] |
| PatchCore | unsupported_rate | ungated_population_far | 80 | 15 | 0.383 [0.157, 0.548] |
| PatchCore | unsupported_rate | ungated_defect_escape | 80 | 15 | 0.017 [-0.128, 0.170] |
| PatchCore | unsupported_rate | ungated_balanced_error_exposure | 80 | 15 | 0.731 [0.526, 0.785] |
| PatchCore | domain_auc | target_image_auroc | 80 | 15 | -0.468 [-0.588, -0.292] |
| PatchCore | domain_auc | ungated_population_far | 80 | 15 | 0.122 [-0.084, 0.247] |
| PatchCore | domain_auc | ungated_defect_escape | 80 | 15 | 0.360 [0.171, 0.512] |
| PatchCore | domain_auc | ungated_balanced_error_exposure | 80 | 15 | 0.679 [0.465, 0.820] |
| PatchCore | weighted_resolution_failure_rate | target_image_auroc | 80 | 15 | -0.388 [-0.508, -0.222] |
| PatchCore | weighted_resolution_failure_rate | ungated_population_far | 80 | 15 | -0.045 [-0.308, 0.140] |
| PatchCore | weighted_resolution_failure_rate | ungated_defect_escape | 80 | 15 | 0.503 [0.270, 0.651] |
| PatchCore | weighted_resolution_failure_rate | ungated_balanced_error_exposure | 80 | 15 | 0.591 [0.379, 0.726] |
| EfficientAD-S/metal_parts | ess_ratio | target_image_auroc | 30 | 5 | -0.021 [-0.243, 0.210] |
| EfficientAD-S/metal_parts | ess_ratio | ungated_population_far | 30 | 5 | -0.683 [-0.933, -0.464] |
| EfficientAD-S/metal_parts | ess_ratio | ungated_defect_escape | 30 | 5 | 0.854 [0.787, 0.925] |
| EfficientAD-S/metal_parts | ess_ratio | ungated_balanced_error_exposure | 30 | 5 | 0.710 [0.508, 0.861] |
| EfficientAD-S/metal_parts | unsupported_rate | target_image_auroc | 30 | 5 | -0.619 [-0.662, -0.602] |
| EfficientAD-S/metal_parts | unsupported_rate | ungated_population_far | 30 | 5 | 0.032 [-0.182, 0.170] |
| EfficientAD-S/metal_parts | unsupported_rate | ungated_defect_escape | 30 | 5 | 0.347 [0.326, 0.417] |
| EfficientAD-S/metal_parts | unsupported_rate | ungated_balanced_error_exposure | 30 | 5 | 0.383 [0.196, 0.513] |
| EfficientAD-S/metal_parts | domain_auc | target_image_auroc | 30 | 5 | -0.268 [-0.288, -0.225] |
| EfficientAD-S/metal_parts | domain_auc | ungated_population_far | 30 | 5 | -0.617 [-0.864, -0.253] |
| EfficientAD-S/metal_parts | domain_auc | ungated_defect_escape | 30 | 5 | 0.892 [0.869, 0.956] |
| EfficientAD-S/metal_parts | domain_auc | ungated_balanced_error_exposure | 30 | 5 | 0.750 [0.382, 0.940] |
| EfficientAD-S/metal_parts | weighted_resolution_failure_rate | target_image_auroc | 30 | 5 | -0.276 [-0.310, -0.233] |
| EfficientAD-S/metal_parts | weighted_resolution_failure_rate | ungated_population_far | 30 | 5 | -0.638 [-0.851, -0.287] |
| EfficientAD-S/metal_parts | weighted_resolution_failure_rate | ungated_defect_escape | 30 | 5 | 0.914 [0.902, 0.948] |
| EfficientAD-S/metal_parts | weighted_resolution_failure_rate | ungated_balanced_error_exposure | 30 | 5 | 0.759 [0.399, 0.954] |
| EfficientAD-S/pcb | ess_ratio | target_image_auroc | 25 | 5 | -0.098 [-0.308, -0.051] |
| EfficientAD-S/pcb | ess_ratio | ungated_population_far | 25 | 5 | -0.255 [-0.389, -0.085] |
| EfficientAD-S/pcb | ess_ratio | ungated_defect_escape | 25 | 5 | -0.255 [-0.361, -0.142] |
| EfficientAD-S/pcb | ess_ratio | ungated_balanced_error_exposure | 25 | 5 | -0.275 [-0.339, -0.170] |
| EfficientAD-S/pcb | unsupported_rate | target_image_auroc | 25 | 5 | NA |
| EfficientAD-S/pcb | unsupported_rate | ungated_population_far | 25 | 5 | NA |
| EfficientAD-S/pcb | unsupported_rate | ungated_defect_escape | 25 | 5 | NA |
| EfficientAD-S/pcb | unsupported_rate | ungated_balanced_error_exposure | 25 | 5 | NA |
| EfficientAD-S/pcb | domain_auc | target_image_auroc | 25 | 5 | NA |
| EfficientAD-S/pcb | domain_auc | ungated_population_far | 25 | 5 | NA |
| EfficientAD-S/pcb | domain_auc | ungated_defect_escape | 25 | 5 | NA |
| EfficientAD-S/pcb | domain_auc | ungated_balanced_error_exposure | 25 | 5 | NA |
| EfficientAD-S/pcb | weighted_resolution_failure_rate | target_image_auroc | 25 | 5 | NA |
| EfficientAD-S/pcb | weighted_resolution_failure_rate | ungated_population_far | 25 | 5 | NA |
| EfficientAD-S/pcb | weighted_resolution_failure_rate | ungated_defect_escape | 25 | 5 | NA |
| EfficientAD-S/pcb | weighted_resolution_failure_rate | ungated_balanced_error_exposure | 25 | 5 | NA |
| EfficientAD-S/piled_bags | ess_ratio | target_image_auroc | 25 | 5 | NA |
| EfficientAD-S/piled_bags | ess_ratio | ungated_population_far | 25 | 5 | NA |
| EfficientAD-S/piled_bags | ess_ratio | ungated_defect_escape | 25 | 5 | NA |
| EfficientAD-S/piled_bags | ess_ratio | ungated_balanced_error_exposure | 25 | 5 | NA |
| EfficientAD-S/piled_bags | unsupported_rate | target_image_auroc | 25 | 5 | NA |
| EfficientAD-S/piled_bags | unsupported_rate | ungated_population_far | 25 | 5 | NA |
| EfficientAD-S/piled_bags | unsupported_rate | ungated_defect_escape | 25 | 5 | NA |
| EfficientAD-S/piled_bags | unsupported_rate | ungated_balanced_error_exposure | 25 | 5 | NA |
| EfficientAD-S/piled_bags | domain_auc | target_image_auroc | 25 | 5 | NA |
| EfficientAD-S/piled_bags | domain_auc | ungated_population_far | 25 | 5 | NA |
| EfficientAD-S/piled_bags | domain_auc | ungated_defect_escape | 25 | 5 | NA |
| EfficientAD-S/piled_bags | domain_auc | ungated_balanced_error_exposure | 25 | 5 | NA |
| EfficientAD-S/piled_bags | weighted_resolution_failure_rate | target_image_auroc | 25 | 5 | NA |
| EfficientAD-S/piled_bags | weighted_resolution_failure_rate | ungated_population_far | 25 | 5 | NA |
| EfficientAD-S/piled_bags | weighted_resolution_failure_rate | ungated_defect_escape | 25 | 5 | NA |
| EfficientAD-S/piled_bags | weighted_resolution_failure_rate | ungated_balanced_error_exposure | 25 | 5 | NA |
| PatchCore/metal_parts | ess_ratio | target_image_auroc | 30 | 5 | -0.536 [-0.626, -0.457] |
| PatchCore/metal_parts | ess_ratio | ungated_population_far | 30 | 5 | -0.014 [-0.292, 0.158] |
| PatchCore/metal_parts | ess_ratio | ungated_defect_escape | 30 | 5 | 0.595 [0.491, 0.685] |
| PatchCore/metal_parts | ess_ratio | ungated_balanced_error_exposure | 30 | 5 | 0.893 [0.846, 0.927] |
| PatchCore/metal_parts | unsupported_rate | target_image_auroc | 30 | 5 | -0.744 [-0.749, -0.744] |
| PatchCore/metal_parts | unsupported_rate | ungated_population_far | 30 | 5 | 0.643 [0.567, 0.731] |
| PatchCore/metal_parts | unsupported_rate | ungated_defect_escape | 30 | 5 | -0.292 [-0.470, -0.104] |
| PatchCore/metal_parts | unsupported_rate | ungated_balanced_error_exposure | 30 | 5 | 0.545 [0.503, 0.619] |
| PatchCore/metal_parts | domain_auc | target_image_auroc | 30 | 5 | -0.573 [-0.578, -0.568] |
| PatchCore/metal_parts | domain_auc | ungated_population_far | 30 | 5 | 0.117 [-0.184, 0.300] |
| PatchCore/metal_parts | domain_auc | ungated_defect_escape | 30 | 5 | 0.601 [0.534, 0.706] |
| PatchCore/metal_parts | domain_auc | ungated_balanced_error_exposure | 30 | 5 | 0.906 [0.887, 0.930] |
| PatchCore/metal_parts | weighted_resolution_failure_rate | target_image_auroc | 30 | 5 | -0.502 [-0.527, -0.498] |
| PatchCore/metal_parts | weighted_resolution_failure_rate | ungated_population_far | 30 | 5 | -0.047 [-0.433, 0.179] |
| PatchCore/metal_parts | weighted_resolution_failure_rate | ungated_defect_escape | 30 | 5 | 0.721 [0.597, 0.815] |
| PatchCore/metal_parts | weighted_resolution_failure_rate | ungated_balanced_error_exposure | 30 | 5 | 0.818 [0.725, 0.897] |
| PatchCore/pcb | ess_ratio | target_image_auroc | 25 | 5 | NA |
| PatchCore/pcb | ess_ratio | ungated_population_far | 25 | 5 | NA |
| PatchCore/pcb | ess_ratio | ungated_defect_escape | 25 | 5 | NA |
| PatchCore/pcb | ess_ratio | ungated_balanced_error_exposure | 25 | 5 | NA |
| PatchCore/pcb | unsupported_rate | target_image_auroc | 25 | 5 | NA |
| PatchCore/pcb | unsupported_rate | ungated_population_far | 25 | 5 | NA |
| PatchCore/pcb | unsupported_rate | ungated_defect_escape | 25 | 5 | NA |
| PatchCore/pcb | unsupported_rate | ungated_balanced_error_exposure | 25 | 5 | NA |
| PatchCore/pcb | domain_auc | target_image_auroc | 25 | 5 | NA |
| PatchCore/pcb | domain_auc | ungated_population_far | 25 | 5 | NA |
| PatchCore/pcb | domain_auc | ungated_defect_escape | 25 | 5 | NA |
| PatchCore/pcb | domain_auc | ungated_balanced_error_exposure | 25 | 5 | NA |
| PatchCore/pcb | weighted_resolution_failure_rate | target_image_auroc | 25 | 5 | NA |
| PatchCore/pcb | weighted_resolution_failure_rate | ungated_population_far | 25 | 5 | NA |
| PatchCore/pcb | weighted_resolution_failure_rate | ungated_defect_escape | 25 | 5 | NA |
| PatchCore/pcb | weighted_resolution_failure_rate | ungated_balanced_error_exposure | 25 | 5 | NA |
| PatchCore/piled_bags | ess_ratio | target_image_auroc | 25 | 5 | NA |
| PatchCore/piled_bags | ess_ratio | ungated_population_far | 25 | 5 | NA |
| PatchCore/piled_bags | ess_ratio | ungated_defect_escape | 25 | 5 | NA |
| PatchCore/piled_bags | ess_ratio | ungated_balanced_error_exposure | 25 | 5 | NA |
| PatchCore/piled_bags | unsupported_rate | target_image_auroc | 25 | 5 | NA |
| PatchCore/piled_bags | unsupported_rate | ungated_population_far | 25 | 5 | NA |
| PatchCore/piled_bags | unsupported_rate | ungated_defect_escape | 25 | 5 | NA |
| PatchCore/piled_bags | unsupported_rate | ungated_balanced_error_exposure | 25 | 5 | NA |
| PatchCore/piled_bags | domain_auc | target_image_auroc | 25 | 5 | NA |
| PatchCore/piled_bags | domain_auc | ungated_population_far | 25 | 5 | NA |
| PatchCore/piled_bags | domain_auc | ungated_defect_escape | 25 | 5 | NA |
| PatchCore/piled_bags | domain_auc | ungated_balanced_error_exposure | 25 | 5 | NA |
| PatchCore/piled_bags | weighted_resolution_failure_rate | target_image_auroc | 25 | 5 | NA |
| PatchCore/piled_bags | weighted_resolution_failure_rate | ungated_population_far | 25 | 5 | NA |
| PatchCore/piled_bags | weighted_resolution_failure_rate | ungated_defect_escape | 25 | 5 | NA |
| PatchCore/piled_bags | weighted_resolution_failure_rate | ungated_balanced_error_exposure | 25 | 5 | NA |

Correlations do not establish causality. A diagnostic claim is supported only when the direction is stable across detectors and the final cluster-bootstrap interval is informative.
