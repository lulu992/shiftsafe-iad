# ShiftSafe-IAD: code and results

This repository accompanies

> D. Ma, "Selective industrial anomaly detection under domain shift: a failure map of calibration resolution and
> feature support", *Engineering Research Express*, 2026. https://doi.org/10.1088/2631-8695/aed13a

It contains the code of the experiments, the numerical results behind every data table and figure, and the scripts that
regenerate them. The per-image anomaly scores, frozen embeddings, and routing decisions of all 36 runs are in the
release asset `per_image_outputs.tar.gz`. Raw benchmark images and model checkpoints are not redistributed.

Quick checks (CPU, no datasets):

```bash
pip install numpy scipy scikit-learn matplotlib
bash scripts/reproduce_tables.sh                                  # regenerates every data table and compares it
tar xzf per_image_outputs.tar.gz
python scripts/check_per_image_outputs.py per_image_outputs       # recounts 12 of 30,700 and 0 of 5,700
```

## Layout

| Path | Content |
|---|---|
| `src/shiftsafe_iad/` | Data adapters (RobustAD, AeBAD-S, MVTec AD 2), weighted conformal thresholds and p-values, cross-fitted density ratios, effective sample size, local support envelope, review-reason accounting, matched review controls |
| `scripts/` | Detector training and score export, embedding export, calibration and review routing (`evaluate_shiftsafe.py`), and all analyses |
| `tests/` | Unit tests (`pytest tests`) |
| `figures/` | Generators for every figure and data table, and the rendered figures |
| `paper/` | generated LaTeX tables of the results; the manuscript itself is not part of this repository |
| `results/analysis/revision/rerun/` | Aggregated results of the five-seed RobustAD matrix (30 runs) and the AeBAD-S pipeline (6 runs) used in the paper |
| `results/external-validation/` | MVTec AD 2 detector pilot results |
| `results/module-pilots/` | Representation-module screening runs (supplement, Section S2) |

Absolute paths and host names of the original machines were replaced in the result files (`<run-root>`, `/workspace`,
`remote-worker`); no numerical value was changed.

## Environment

Python 3.12, PyTorch 2.5.1 with CUDA 12.4, Anomalib 2.4.2, 32-bit floating
point, batch size 1. EfficientAD-S was trained on NVIDIA A100 GPUs and PatchCore
on NVIDIA L40S GPUs.

```bash
pip install -e ".[train,baseline,dev]"
```

## Data

- RobustAD, revision `82c642b2d18be60f2dab104f8dd4dea1f4ccfacb` of the
  Hugging Face dataset `AmazonScience/RobustAD`.
- AeBAD (AeBAD-S), official release.
- MVTec AD 2, official release; only public-test labels are used.
- Imagenette, the penalty data of EfficientAD-S.

## Reproducing one run

All run directories must lie under `$SHIFTSAFE_REMOTE_ROOT`.

```bash
export SHIFTSAFE_REMOTE_ROOT=/path/to/runs
# EfficientAD-S (category: metal_parts, pcb, piled_bags, or aebad_s)
python scripts/run_efficientad_baseline.py --category metal_parts --seed 42 \
  --max-steps 70000 --val-split-ratio 0.2 --quantile-split train \
  --artifact-type comparison_ready --output-root "$OUT" \
  --dataset-root "$DATA" --imagenette-root "$IMAGENETTE"
python scripts/extract_efficientad_embeddings.py --run-dir "$RUN" \
  --dataset-root "$DATA" --imagenette-root "$IMAGENETTE"
# PatchCore
python scripts/run_patchcore_baseline.py --category metal_parts --seed 42 \
  --val-split-ratio 0.2 --artifact-type comparison_ready \
  --output-root "$OUT" --dataset-root "$DATA"
python scripts/extract_patchcore_embeddings.py --run-dir "$RUN" --dataset-root "$DATA"
# Score audit, calibration, and review routing
python scripts/audit_score_consistency.py --run-dir "$RUN" --output "$RUN/score-consistency.json"
for mode in mixed score_trimmed oracle_normal prospective; do
  python scripts/evaluate_shiftsafe.py --run-dir "$RUN" --target-pool-mode "$mode" --seed 42
done
```

The sensitivity configurations rerun `evaluate_shiftsafe.py` with one of
`--neighbors`, `--support-quantile`, `--pca-components`, `--weight-clip-max`,
or `--alpha` changed and an `--analysis-tag`.

## Reproducing the analyses, tables, and figures

| Output | Script |
|---|---|
| Matrix summaries, detector and calibration statistics, matched controls, review reasons | `scripts/build_final_analysis.py --root <runs> --seeds 42,123,2026,7,99` |
| Paired bootstrap intervals for the matched controls | `scripts/analyze_matched_control_uncertainty.py` |
| Gate sensitivity, risk-coverage frontier, prospective split (Figure 6) | `scripts/analyze_gate_sensitivity.py` |
| ESS-threshold sweep (Figure 4 paths) | `scripts/analyze_ess_threshold_sweep.py` |
| Density-ratio-free gates | `scripts/analyze_density_free_gates.py` |
| Calibration-size requirement (equation 7) | `scripts/analyze_calibration_size.py` |
| Predictive value of the calibration-size check; conditional errors of Table 6 | `scripts/analyze_feasibility_predictiveness.py` |
| Source-condition negative control (Table 9) | `scripts/analyze_source_negative_control.py` |
| Controlled synthetic test of the calibration-size requirement (Section 5.9, Figure 7; CPU only, fixed seed) | `scripts/analyze_synthetic_calibration_size.py --reps 100 --output-json results/analysis/revision/rerun/synthetic-calibration-size.json --output-markdown results/analysis/revision/rerun/synthetic-calibration-size.md` |
| AeBAD-S PatchCore protocol check (training-set size and preprocessing) | `scripts/check_aebad_patchcore_protocol.py` |
| Density-ratio and reference-pool diagnostics | `scripts/analyze_density_ratio_diagnostics.py` |
| Score post-processing audit | `scripts/analyze_score_clipping.py` |
| Comparison with the earlier three-seed execution | `scripts/compare_rerun_to_original.py` |
| Table 3 | `figures/gen_table_reference_pools.py` |
| Table 5, Figure 2 | `figures/gen_table3_detector_robustness.py`, `figures/gen_fig2_detector_robustness.py` |
| Table 6, Figure 4 | `figures/gen_table4_calibration_review.py`, `figures/gen_fig4_operating_points.py` |
| Table 8 | `scripts/summarize_external_validation.py` |
| Table 4 | `scripts/summarize_efficiency.py`, `figures/gen_table_efficiency.py` |
| Table 7 | `scripts/analyze_abstention_decomposition.py`, `figures/gen_table_abstention.py` |
| Table 9 | `figures/gen_table_negative_control.py` |
| Figure 1 | schematic (not generated from data) |
| Figures 3, 5, 6, 7 | `figures/gen_fig3_score_space_audit.py`, `gen_fig5_review_failure_map.py`, `gen_fig6_gate_sensitivity.py`, `gen_fig7_synthetic_calibration_size.py` |
| Supplementary tables | `scripts/build_supplement_tables.py`; Table S13 and the Section 5.9 macros: `scripts/build_synthetic_tables.py` |

The figure and table generators read only the files in
`results/analysis/revision/`, so they run without GPUs or datasets.

## Per-image outputs

`per_image_outputs/<group>/.../<run>/` with `<group>` = `comparison-ready` (EfficientAD-S, RobustAD),
`patchcore-baseline` (PatchCore, RobustAD), and `aebad-s-full` (both detectors, AeBAD-S). Each run holds `scores/`
(one JSON line per image), `embeddings/` (frozen features), and `shiftsafe/<configuration>/shift-<k>-decisions.npz`
with the scores, density ratios, thresholds, p-values, and review flags of every image. Shift 0 is the source
condition; `mixed` is the primary configuration. Image paths are relative to the dataset roots.

## License

MIT (see `LICENSE`); third-party code is listed in `THIRD_PARTY_NOTICES.md`. RobustAD, AeBAD, and MVTec AD 2 keep their
own licences.
