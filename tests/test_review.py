import unittest

import numpy as np

from shiftsafe_iad.calibration.review import review_reason_breakdown


class ReviewReasonBreakdownTests(unittest.TestCase):
    def test_counts_overlapping_reasons_by_class(self) -> None:
        labels = np.asarray([0, 0, 0, 0, 1, 1, 1, 1, 1])
        resolution = np.asarray([0, 1, 0, 0, 0, 1, 1, 0, 1])
        ess = np.asarray([0, 0, 1, 0, 0, 1, 0, 1, 1])
        support = np.asarray([0, 0, 0, 1, 0, 0, 1, 1, 1])
        full_review = resolution | ess | support

        result = review_reason_breakdown(
            labels,
            resolution,
            ess,
            support,
            full_review=full_review,
        )

        self.assertEqual(result["schema_version"], 1)
        self.assertEqual(result["strata"]["all"]["denominator"], 9)
        self.assertEqual(result["strata"]["all"]["reviewed_count"], 7)
        self.assertEqual(result["strata"]["normal"]["reviewed_count"], 3)
        self.assertEqual(result["strata"]["anomalous"]["reviewed_count"], 4)
        anomalous = result["strata"]["anomalous"]
        self.assertEqual(anomalous["exclusive"]["none"]["count"], 1)
        self.assertEqual(anomalous["exclusive"]["resolution_ess"]["count"], 1)
        self.assertEqual(
            anomalous["exclusive"]["resolution_local_support"]["count"],
            1,
        )
        self.assertEqual(
            anomalous["exclusive"]["ess_local_support"]["count"],
            1,
        )
        self.assertEqual(
            anomalous["exclusive"]["resolution_ess_local_support"]["count"],
            1,
        )
        self.assertAlmostEqual(anomalous["reviewed_rate"], 0.8)

    def test_empty_stratum_uses_null_rates(self) -> None:
        result = review_reason_breakdown(
            np.zeros(3, dtype=np.int8),
            np.zeros(3, dtype=bool),
            np.zeros(3, dtype=bool),
            np.zeros(3, dtype=bool),
        )

        anomalous = result["strata"]["anomalous"]
        self.assertEqual(anomalous["denominator"], 0)
        self.assertIsNone(anomalous["reviewed_rate"])
        self.assertIsNone(anomalous["marginal"]["ess"]["rate"])

    def test_validates_shapes_labels_and_union(self) -> None:
        zeros = np.zeros(3, dtype=bool)
        with self.assertRaisesRegex(ValueError, "binary"):
            review_reason_breakdown(np.asarray([0, 1, 2]), zeros, zeros, zeros)
        with self.assertRaisesRegex(ValueError, "equal shape"):
            review_reason_breakdown(
                np.asarray([0, 1, 1]),
                np.zeros(2),
                zeros,
                zeros,
            )
        with self.assertRaisesRegex(ValueError, "does not equal"):
            review_reason_breakdown(
                np.asarray([0, 1, 1]),
                np.asarray([1, 0, 0]),
                zeros,
                zeros,
                full_review=zeros,
            )


if __name__ == "__main__":
    unittest.main()
