#!/usr/bin/env bash
# Regenerate every data table of the paper from the stored summaries (CPU, no datasets) and compare with paper/tables.
set -euo pipefail
cd "$(dirname "$0")/.."
A=results/analysis/revision/rerun
python figures/gen_table_reference_pools.py --input $A/density-ratio-diagnostics-robustad.json --output paper/tables/table_reference_pools.tex
python figures/gen_table_efficiency.py
python figures/gen_table3_detector_robustness.py --input $A/rerun-30/repeated.json --raw-root $A/score-consistency --output paper/tables/table3_detector_robustness.tex
python figures/gen_table4_calibration_review.py --input $A/rerun-30/risk-coverage-rows.json --conditional $A/feasibility-predictiveness-robustad.json --output paper/tables/table4_calibration_review.tex
python figures/gen_table_abstention.py
python scripts/summarize_external_validation.py
python figures/gen_table_negative_control.py --input $A/source-negative-control-robustad.json --input $A/source-negative-control-aebad.json --output paper/tables/table_negative_control.tex
python scripts/build_synthetic_tables.py
git diff --exit-code -- paper/tables && echo "all tables identical to the stored versions"
