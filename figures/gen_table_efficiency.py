#!/usr/bin/env python3
"""Generate the efficiency-endpoint table promised in section 4.4.

Reads scripts/summarize_efficiency.py output (detector runs) and the
/usr/bin/time logs of one complete calibration audit per detector, and writes
paper/tables/table_efficiency.tex.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re


def parse_args() -> argparse.Namespace:
    root = Path(__file__).resolve().parents[1]
    r2 = root / "results/analysis/revision/r2"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--efficiency", type=Path, default=r2 / "efficiency.json")
    parser.add_argument("--timing-efficientad", type=Path,
                        default=r2 / "timing-efficientad-s-baseline-metal_parts-seed42-v20-qtrain.log")
    parser.add_argument("--timing-patchcore", type=Path, default=r2 / "timing-patchcore-metal_parts-seed42-v20.log")
    parser.add_argument("--output", type=Path, default=root / "paper/tables/table_efficiency.tex")
    return parser.parse_args()


def timing(path: Path) -> tuple[float, float]:
    text = path.read_text(errors="replace")
    if not re.search(r"Exit status: 0", text):
        raise RuntimeError(f"audit timing run failed: {path}")
    clock = re.search(r"Elapsed \(wall clock\) time \(h:mm:ss or m:ss\): ([\d:.]+)", text).group(1)
    parts = [float(p) for p in clock.split(":")]
    seconds = sum(v * 60 ** i for i, v in enumerate(reversed(parts)))
    rss_mib = float(re.search(r"Maximum resident set size \(kbytes\): (\d+)", text).group(1)) / 1024
    return seconds, rss_mib


def fmt(v: float) -> str:
    return f"{v:.0f}" if v >= 10 else f"{v:.1f}"


def gpu_label(gpus: list[str]) -> str:
    labels = sorted({("A100" if "A100" in g else "L40S" if "L40S" in g else g) for g in gpus})
    return ", ".join(labels)


def main() -> int:
    args = parse_args()
    eff = json.loads(args.efficiency.read_text())
    order = {("RobustAD", "EfficientAD-S"): 0, ("RobustAD", "PatchCore"): 1,
             ("AeBAD-S", "EfficientAD-S"): 2, ("AeBAD-S", "PatchCore"): 3}
    summary = sorted(eff["summary"], key=lambda s: order[(s["benchmark"], s["detector"])])
    lines = [
        r"\begin{table}[t]",
        r"\centering",
        r"\footnotesize",
        r"\setlength{\tabcolsep}{4pt}",
        r"\caption{Efficiency endpoints of the detector runs (one GPU each) and of one complete "
        r"calibration audit. Training time is the median with the range over runs in parentheses; "
        r"evaluation covers testing every domain and exporting scores and embeddings. Several "
        r"EfficientAD-S runs shared an A100 with up to three others, so their times are upper bounds "
        r"for a dedicated GPU. GPU-hours sum the wall-clock time of all runs of a row. The audit row "
        r"is the CPU time for all seven metal-part domains of one seed with 256 randomization "
        r"repetitions.}",
        r"\label{tab:efficiency}",
        r"\begin{tabular}{@{}llrlrrrr@{}}",
        r"\toprule",
        r"Benchmark & Detector & Runs & GPU & Training (min) & Evaluation & Peak GPU & GPU-hours \\",
        r" & & & & & (min) & memory (GiB) & \\",
        r"\midrule",
    ]
    prev = None
    for s in summary:
        t = s["training_minutes"]
        bench = s["benchmark"] if s["benchmark"] != prev else ""
        prev = s["benchmark"]
        lines.append(
            f"{bench} & {s['detector']} & {s['runs']} & {gpu_label(s['gpus'])} & "
            f"{fmt(t['median'])} ({fmt(t['min'])}--{fmt(t['max'])}) & {s['evaluation_minutes']['median']:.1f} & "
            f"{s['peak_memory_gib']['max']:.2f} & {s['gpu_hours_total']:.1f} \\\\"
        )
    ead_s, ead_m = timing(args.timing_efficientad)
    pc_s, pc_m = timing(args.timing_patchcore)
    lines += [
        r"\midrule",
        r"\multicolumn{8}{@{}p{0.97\textwidth}@{}}{Calibration audit of one complete run on four CPU cores, no GPU: "
        f"{ead_s:.0f}\\,s (EfficientAD-S), {pc_s:.0f}\\,s (PatchCore), "
        f"at most {max(ead_m, pc_m):.0f}\\,MiB memory.}} \\\\",
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
        "",
    ]
    args.output.write_text("\n".join(lines), encoding="utf-8")
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
