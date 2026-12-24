import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from shiftsafe_iad.analysis import aggregate_metric, summarize_result  # noqa: E402


def row(shift: int, score: float) -> dict:
    return {"shift": shift, "metrics": [{"image_AUROC": score}]}


class RobustADAnalysisTest(unittest.TestCase):
    def test_ard_clips_target_improvements(self) -> None:
        summary = aggregate_metric(
            [row(0, 0.8), row(1, 0.9), row(2, 0.6), row(3, 0.4)],
            "image_AUROC",
        )
        self.assertAlmostEqual(summary["ard"], -0.2)
        self.assertAlmostEqual(summary["relative_ard_percent"], -25.0)
        self.assertEqual(summary["worst_target_shift"], 3)
        self.assertAlmostEqual(summary["target_mean"], 0.6333333333333333)

    def test_missing_optional_pixel_metrics_are_omitted(self) -> None:
        summary = summarize_result(
            {
                "status": "complete",
                "run_id": "example",
                "results": [row(0, 0.8), row(1, 0.7)],
            }
        )
        self.assertEqual(set(summary["metrics"]), {"image_AUROC"})

    def test_incomplete_run_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            summarize_result({"status": "running", "results": [row(0, 0.8)]})


if __name__ == "__main__":
    unittest.main()
