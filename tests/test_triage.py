import unittest

import numpy as np

from shiftsafe_iad.calibration.triage import (
    matched_random_review_masks,
    matched_score_margin_review_masks,
)


class MatchedReviewTests(unittest.TestCase):
    def test_random_review_matches_automatic_count_and_seed(self) -> None:
        reference = np.asarray([False, True, False, True, True])
        first = matched_random_review_masks(
            reference,
            repeats=32,
            generator=np.random.default_rng(17),
        )
        second = matched_random_review_masks(
            reference,
            repeats=32,
            generator=np.random.default_rng(17),
        )
        np.testing.assert_array_equal(first, second)
        np.testing.assert_array_equal((~first).sum(axis=1), np.full(32, 2))

    def test_random_review_handles_full_review(self) -> None:
        masks = matched_random_review_masks(
            np.ones(4, dtype=bool),
            repeats=3,
            generator=np.random.default_rng(1),
        )
        self.assertTrue(masks.all())

    def test_score_margin_automates_both_confident_sides(self) -> None:
        p_values = np.asarray([[0.0, 0.05, 0.50, 1.0]])
        review = matched_score_margin_review_masks(
            p_values,
            alpha=0.05,
            automatic_count=2,
        )
        np.testing.assert_array_equal(
            review,
            np.asarray([[False, True, True, False]]),
        )

    def test_score_margin_rejects_invalid_count(self) -> None:
        with self.assertRaises(ValueError):
            matched_score_margin_review_masks(
                np.asarray([[0.1, 0.2]]),
                alpha=0.05,
                automatic_count=3,
            )


if __name__ == "__main__":
    unittest.main()
