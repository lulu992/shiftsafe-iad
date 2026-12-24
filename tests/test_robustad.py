import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from shiftsafe_iad.data import resolve_domain  # noqa: E402


class RobustADLayoutTest(unittest.TestCase):
    def test_metal_parts_shift_paths(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            domain = resolve_domain(root, "metal_parts", 6)
            category_root = Path(root).resolve() / "MetalParts"
            self.assertEqual(
                domain.train_normal,
                category_root / "metal_parts_data_dir_train" / "normal",
            )
            self.assertEqual(
                domain.test_abnormal,
                category_root / "metal_parts_data_dir_test6" / "anomaly",
            )
            self.assertEqual(
                domain.mask_dir,
                category_root / "metal_parts_data_dir_test6" / "masks",
            )

    def test_piled_bags_has_no_pixel_masks(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            domain = resolve_domain(root, "piled_bags", 0)
            self.assertIsNone(domain.mask_dir)

    def test_invalid_shift_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            resolve_domain("/tmp/RobustAD", "pcb", 6)


if __name__ == "__main__":
    unittest.main()
