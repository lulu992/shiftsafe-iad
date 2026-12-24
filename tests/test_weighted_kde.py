import sys
import unittest
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from shiftsafe_iad.calibration import (  # noqa: E402
    select_loo_bandwidth,
    weighted_kde_tail_probability,
)


class WeightedKDETest(unittest.TestCase):
    def test_symmetric_calibration_has_half_tail_at_center(self) -> None:
        result = weighted_kde_tail_probability([-1, 1], [1, 1], [0], 0.5)
        self.assertAlmostEqual(float(result[0]), 0.5)

    def test_tail_probability_decreases_with_score(self) -> None:
        result = weighted_kde_tail_probability(
            [0, 1, 2], [1, 1, 1], [-1, 1, 3], 0.4
        )
        self.assertTrue(np.all(np.diff(result) < 0))

    def test_loo_bandwidth_is_positive_and_deterministic(self) -> None:
        scores = [0.0, 0.2, 0.5, 0.9, 1.1]
        weights = [1.0, 2.0, 1.0, 0.5, 1.5]
        first = select_loo_bandwidth(scores, weights)
        second = select_loo_bandwidth(scores, weights)
        self.assertGreater(first, 0)
        self.assertEqual(first, second)

    def test_invalid_bandwidth_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            weighted_kde_tail_probability([0, 1], [1, 1], [0], 0)


if __name__ == "__main__":
    unittest.main()
