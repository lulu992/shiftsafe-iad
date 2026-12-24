import math
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from shiftsafe_iad.calibration import (  # noqa: E402
    effective_sample_size,
    randomized_weighted_conformal_p_values,
    weighted_conformal_threshold,
)


class WeightedConformalTest(unittest.TestCase):
    def test_equal_weights_match_split_conformal_order_statistic(self) -> None:
        threshold = weighted_conformal_threshold(
            calibration_scores=[0.1, 0.2, 0.3, 0.4],
            calibration_weights=[1, 1, 1, 1],
            query_weight=1,
            alpha=0.4,
        )
        self.assertEqual(threshold, 0.3)

    def test_insufficient_calibration_mass_returns_infinity(self) -> None:
        threshold = weighted_conformal_threshold(
            calibration_scores=[0.1, 0.2, 0.3],
            calibration_weights=[1, 1, 1],
            query_weight=1,
            alpha=0.05,
        )
        self.assertTrue(math.isinf(threshold))

    def test_effective_sample_size_penalizes_concentration(self) -> None:
        self.assertEqual(effective_sample_size([1, 1, 1, 1]), 4.0)
        self.assertLess(effective_sample_size([0.1, 0.1, 0.1, 10]), 2.0)

    def test_nonpositive_weight_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            weighted_conformal_threshold([0.1], [0.0], 1.0, 0.1)

    def test_randomized_p_value_uses_query_mass_below_resolution_floor(self) -> None:
        p_value = randomized_weighted_conformal_p_values(
            calibration_scores=[0.1, 0.2, 0.3],
            calibration_weights=[1, 1, 1],
            query_scores=[0.4],
            query_weights=[1],
            uniforms=[0.1],
        )
        self.assertAlmostEqual(float(p_value[0]), 0.025)

    def test_randomized_p_value_randomizes_query_and_tie_mass(self) -> None:
        p_value = randomized_weighted_conformal_p_values(
            calibration_scores=[0.2],
            calibration_weights=[1],
            query_scores=[0.2],
            query_weights=[1],
            uniforms=[0.5],
        )
        self.assertAlmostEqual(float(p_value[0]), 0.5)

    def test_randomized_p_value_rejects_invalid_uniform(self) -> None:
        with self.assertRaises(ValueError):
            randomized_weighted_conformal_p_values(
                calibration_scores=[0.1],
                calibration_weights=[1],
                query_scores=[0.2],
                query_weights=[1],
                uniforms=[1.1],
            )


if __name__ == "__main__":
    unittest.main()
