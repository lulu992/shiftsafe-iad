from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import unittest

import numpy as np


REPO = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "evaluate_shiftsafe",
    REPO / "scripts" / "evaluate_shiftsafe.py",
)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def target(n: int = 40) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(3)
    return {
        "gt_label": (np.arange(n) % 3 == 0).astype(np.int8),
        "pred_score": rng.normal(size=n),
    }


class TargetReferenceTests(unittest.TestCase):
    def test_existing_modes_are_unchanged(self) -> None:
        batch = target()
        self.assertTrue(MODULE.select_target_reference(batch, "mixed", 0.5).all())
        np.testing.assert_array_equal(
            MODULE.select_target_reference(batch, "oracle_normal", 0.5),
            batch["gt_label"] == 0,
        )
        trimmed = MODULE.select_target_reference(batch, "score_trimmed", 0.5)
        self.assertEqual(int(trimmed.sum()), 20)
        self.assertLess(batch["pred_score"][trimmed].max(), batch["pred_score"][~trimmed].min())

    def test_prospective_split_is_disjoint_sized_and_seeded(self) -> None:
        batch = target()
        first = MODULE.select_target_reference(batch, "prospective", 0.5, seed=42, shift=2)
        again = MODULE.select_target_reference(batch, "prospective", 0.5, seed=42, shift=2)
        other = MODULE.select_target_reference(batch, "prospective", 0.5, seed=42, shift=3)
        np.testing.assert_array_equal(first, again)
        self.assertEqual(int(first.sum()), 20)
        self.assertEqual(int((~first).sum()), 20)
        self.assertFalse(np.array_equal(first, other))

    def test_prospective_split_ignores_labels_and_scores(self) -> None:
        batch = target()
        flipped = {
            "gt_label": 1 - batch["gt_label"],
            "pred_score": -batch["pred_score"],
        }
        np.testing.assert_array_equal(
            MODULE.select_target_reference(batch, "prospective", 0.5, seed=7, shift=1),
            MODULE.select_target_reference(flipped, "prospective", 0.5, seed=7, shift=1),
        )

    def test_prospective_split_needs_both_parts(self) -> None:
        with self.assertRaises(ValueError):
            MODULE.select_target_reference(target(4), "prospective", 1.0, seed=1, shift=1)

    def test_analysis_identifier(self) -> None:
        self.assertEqual(MODULE.analysis_id("prospective", 0.5), "prospective-f50")
        self.assertEqual(MODULE.analysis_id("score_trimmed", 0.5), "score-trimmed-f50")
        self.assertEqual(MODULE.analysis_id("mixed", 0.5), "mixed")


if __name__ == "__main__":
    unittest.main()
