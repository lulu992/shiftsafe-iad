import importlib.util
import unittest

import numpy as np


@unittest.skipUnless(
    importlib.util.find_spec("sklearn") is not None,
    "scikit-learn is not installed",
)
class DensityRatioTests(unittest.TestCase):
    def test_masked_reference_predicts_every_target(self) -> None:
        from shiftsafe_iad.calibration.density_ratio import crossfit_density_ratio

        rng = np.random.default_rng(7)
        source = rng.normal(0.0, 1.0, size=(30, 6))
        target = rng.normal(1.0, 1.0, size=(24, 6))
        reference = np.zeros(len(target), dtype=bool)
        reference[:12] = True
        result = crossfit_density_ratio(
            source,
            target,
            target_reference_mask=reference,
            n_splits=3,
            pca_components=4,
            random_state=11,
        )

        self.assertEqual(result.source_weights.shape, (30,))
        self.assertEqual(result.target_weights.shape, (24,))
        self.assertTrue(np.isfinite(result.target_weights).all())
        self.assertTrue((result.target_weights > 0).all())
        self.assertAlmostEqual(float(result.source_weights.mean()), 1.0)
        self.assertGreater(result.domain_auc, 0.5)

    def test_reference_mask_length_is_validated(self) -> None:
        from shiftsafe_iad.calibration.density_ratio import crossfit_density_ratio

        with self.assertRaises(ValueError):
            crossfit_density_ratio(
                np.ones((10, 2)),
                np.ones((10, 2)),
                target_reference_mask=np.ones(9, dtype=bool),
            )


if __name__ == "__main__":
    unittest.main()
