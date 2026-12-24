import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from shiftsafe_iad.data import resolve_aebad_s_domain  # noqa: E402


class AeBADLayoutTest(unittest.TestCase):
    def test_aebad_s_condition_paths(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            domain = resolve_aebad_s_domain(root, "illumination")
            dataset_root = Path(root).resolve() / "content" / "AeBAD" / "AeBAD_S"
            self.assertEqual(
                domain.train_normal,
                (
                    dataset_root / "train" / "good" / "background",
                    dataset_root / "train" / "good" / "illumination",
                    dataset_root / "train" / "good" / "view",
                ),
            )
            self.assertEqual(
                domain.test_normal,
                dataset_root / "test" / "good" / "illumination",
            )
            self.assertEqual(
                domain.test_abnormal[0],
                dataset_root / "test" / "ablation" / "illumination",
            )
            self.assertEqual(
                domain.mask_dir[-1],
                dataset_root / "ground_truth" / "groove" / "illumination",
            )

    def test_invalid_condition_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            resolve_aebad_s_domain("/tmp/AeBAD", "exposure")


if __name__ == "__main__":
    unittest.main()
