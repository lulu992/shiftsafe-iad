import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from shiftsafe_iad.data import resolve_mvtec_ad2_domain  # noqa: E402


class MVTecAD2LayoutTest(unittest.TestCase):
    def test_public_test_paths(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            domain = resolve_mvtec_ad2_domain(root, "sheet_metal")
            category_root = (
                Path(root).resolve() / "content" / "mvtec_ad_2" / "sheet_metal"
            )
            self.assertEqual(domain.train_normal, category_root / "train" / "good")
            self.assertEqual(
                domain.validation_normal,
                category_root / "validation" / "good",
            )
            self.assertEqual(
                domain.test_abnormal,
                category_root / "test_public" / "bad",
            )
            self.assertEqual(
                domain.mask_dir,
                category_root / "test_public" / "ground_truth",
            )

    def test_invalid_category_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            resolve_mvtec_ad2_domain("/tmp/MVTec-AD-2", "screw")


if __name__ == "__main__":
    unittest.main()
