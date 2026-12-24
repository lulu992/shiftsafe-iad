import sys
import unittest
from pathlib import Path

try:
    import torch
except ModuleNotFoundError:
    torch = None


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

if torch is not None:
    from shiftsafe_iad.models.efficientad_crossnorm import (  # noqa: E402
        cross_normalize,
        instance_statistics,
    )


@unittest.skipUnless(torch is not None, "PyTorch is available only in the remote env")
class CrossNormTest(unittest.TestCase):
    def test_cross_normalize_transfers_channel_statistics(self) -> None:
        content = torch.arange(48, dtype=torch.float32).reshape(1, 3, 4, 4)
        style = torch.flip(content * 2 + 7, dims=(-1,))
        output = cross_normalize(content, style)
        output_mean, output_std = instance_statistics(output)
        style_mean, style_std = instance_statistics(style)
        self.assertTrue(torch.allclose(output_mean, style_mean, atol=1e-4))
        self.assertTrue(torch.allclose(output_std, style_std, atol=1e-4))

    def test_shape_mismatch_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            cross_normalize(torch.zeros(1, 3, 4, 4), torch.zeros(1, 3, 2, 2))


if __name__ == "__main__":
    unittest.main()
