#!/usr/bin/env python3
"""Summarize external-validation results and write Table 5.

AeBAD-S rows come from the full pipeline re-executed for the revision
(``results/analysis/revision/rerun/aebad-score-consistency``: both detectors,
EfficientAD-S at 70,000 steps, three seeds) and report the benchmark AUROC as
mean and sample standard deviation over seeds. MVTec AD 2 rows remain the
seed-42 PatchCore pilot. The CSV keeps the original pilot rows.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from statistics import mean, stdev


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULT_ROOT = PROJECT_ROOT / "results" / "external-validation"
TABLE_DIR = PROJECT_ROOT / "paper" / "tables"
AEBAD_FULL_ROOT = (
    PROJECT_ROOT / "results" / "analysis" / "revision" / "rerun" / "aebad-score-consistency"
)
AEBAD_CONDITIONS = {0: "same", 1: "background", 2: "illumination", 3: "view"}


def aebad_full_pipeline() -> tuple[dict[tuple[str, str], list[float]], dict[str, int], list[int]]:
    """Per (condition, detector) benchmark AUROCs over seeds from the full runs."""
    values: dict[tuple[str, str], list[float]] = {}
    images: dict[str, int] = {}
    seeds: set[int] = set()
    for path in sorted(AEBAD_FULL_ROOT.glob("*/*/score-consistency.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        if payload.get("status") != "complete":
            raise ValueError(f"Incomplete score audit: {path}")
        run_id = str(payload["run_id"])
        detector = "patchcore" if run_id.startswith("patchcore") else "efficientad_s"
        seeds.add(int(run_id.split("-seed")[1].split("-")[0]))
        for row in payload["shifts"]:
            condition = AEBAD_CONDITIONS[int(row["shift"])]
            values.setdefault((condition, detector), []).append(float(row["reported_image_auroc"]))
            images[condition] = int(row["common_count"])
    return values, images, sorted(seeds)


def metric_value(payload: dict) -> float:
    result = payload["results"][0]
    metrics = result["metrics"]
    if isinstance(metrics, list):
        metrics = metrics[0]
    return float(metrics["image_AUROC"])


def collect_rows() -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for path in sorted((RESULT_ROOT / "aebad-s").glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        detector = str(payload["detector"])
        budget = "5000 steps" if detector == "efficientad_s" else "1 epoch"
        for result in payload["results"]:
            metrics = result["metrics"]
            if isinstance(metrics, list):
                metrics = metrics[0]
            rows.append(
                {
                    "dataset": "AeBAD-S",
                    "unit": str(result["condition"]),
                    "detector": detector,
                    "seed": int(payload["seed"]),
                    "budget": budget,
                    "num_images": int(result["num_images"]),
                    "image_auroc": float(metrics["image_AUROC"]),
                    "source_file": path.as_posix(),
                }
            )
    for path in sorted((RESULT_ROOT / "mvtec-ad-2").glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        rows.append(
            {
                "dataset": "MVTec AD 2",
                "unit": str(payload["category"]),
                "detector": str(payload["detector"]),
                "seed": int(payload["seed"]),
                "budget": "1 epoch",
                "num_images": int(payload["results"][0]["num_images"]),
                "image_auroc": metric_value(payload),
                "source_file": path.as_posix(),
            }
        )
    return rows


def detector_label(detector: str) -> str:
    return {"efficientad_s": "EfficientAD-S", "patchcore": "PatchCore"}[detector]


def write_csv(rows: list[dict[str, object]]) -> Path:
    out = RESULT_ROOT / "external_validation_summary.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return out


UNIT_LABELS = {
    "same": "Same",
    "background": "Background",
    "illumination": "Illumination",
    "view": "View",
    "can": "Can",
    "fabric": "Fabric",
    "fruit_jelly": "Fruit jelly",
    "rice": "Rice",
    "sheet_metal": "Sheet metal",
    "vial": "Vial",
    "wallplugs": "Wall plugs",
    "walnuts": "Walnuts",
}
DATASET_LABELS = {"AeBAD-S": "AeBAD-S", "MVTec AD 2": "MVTec AD 2 (public test)"}


def write_latex(rows: list[dict[str, object]]) -> Path:
    out = TABLE_DIR / "table5_external_validation_pilots.tex"
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    auroc: dict[tuple[str, str, str], float] = {}
    images: dict[tuple[str, str], int] = {}
    units: list[tuple[str, str]] = []
    for row in rows:
        key = (str(row["dataset"]), str(row["unit"]))
        if key not in images:
            units.append(key)
        images[key] = int(row["num_images"])
        auroc[(*key, str(row["detector"]))] = float(row["image_auroc"])

    full, full_images, full_seeds = aebad_full_pipeline()
    if full:
        units = [("AeBAD-S", unit) for unit in AEBAD_CONDITIONS.values()] + [
            key for key in units if key[0] != "AeBAD-S"
        ]
        for unit, count in full_images.items():
            images[("AeBAD-S", unit)] = count

    def cell(dataset: str, unit: str, detector: str) -> str:
        if dataset == "AeBAD-S" and full:
            values = full[(unit, detector)]
            return f"${100 * mean(values):.1f} \\pm {100 * stdev(values):.1f}$"
        value = auroc.get((dataset, unit, detector))
        return "\\textemdash" if value is None else f"{100 * value:.1f}"

    lines = [
        "\\begin{table}[t]",
        "\\centering",
        "\\small",
        "\\caption{External image AUROC (\\%). AeBAD-S runs the complete RobustAD "
        "pipeline, including detector training with the same budgets "
        "(EfficientAD-S 70,000 steps), score export, calibration, and review "
        "routing; values are mean $\\pm$ sample standard deviation over seeds "
        + ", ".join(str(seed) for seed in full_seeds[:-1])
        + f", and {full_seeds[-1]}, and Same is the source-condition test split. "
        "MVTec AD 2 is a seed-42 PatchCore pilot on public-test labels only "
        "(private-test labels remain on the official server) and does not apply "
        "calibration or review routing. A dash marks a configuration that was not "
        "run.}",
        "\\label{tab:external-validation-pilots}",
        "\\smallskip",
        "\\begin{tabular}{@{}llrrr@{}}",
        "\\toprule",
        "Dataset & Condition or category & Test & PatchCore & EfficientAD-S \\\\",
        " & & images & & \\\\",
        "\\midrule",
    ]
    previous = None
    for dataset, unit in units:
        if previous is not None and dataset != previous:
            lines.append("\\addlinespace")
        label = DATASET_LABELS[dataset] if dataset != previous else ""
        lines.append(
            f"{label} & {UNIT_LABELS[unit]} & {images[(dataset, unit)]} & "
            f"{cell(dataset, unit, 'patchcore')} & "
            f"{cell(dataset, unit, 'efficientad_s')} \\\\"
        )
        previous = dataset
    lines.extend(["\\bottomrule", "\\end{tabular}", "\\end{table}", ""])
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def main() -> int:
    rows = collect_rows()
    if not rows:
        raise SystemExit("No external-validation result JSON files found.")
    csv_path = write_csv(rows)
    tex_path = write_latex(rows)
    print(f"Wrote {csv_path}")
    print(f"Wrote {tex_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
