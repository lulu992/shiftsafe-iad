import sys
import unittest
from pathlib import Path

try:
    import pywt  # noqa: F401
    import torch
    from torch import nn
except ModuleNotFoundError:
    torch = None


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

if torch is not None:
    from shiftsafe_iad.models.efficientad_wtconv import (  # noqa: E402
        EfficientAdWTConvConv3,
        ResidualWTConvAdapter,
        WTConv2d,
    )


@unittest.skipUnless(torch is not None, "Remote training dependencies required")
class WTConvTest(unittest.TestCase):
    def test_zero_scale_preserves_base_layer_exactly(self) -> None:
        torch.manual_seed(7)
        base = nn.Conv2d(8, 8, kernel_size=3, padding=1)
        adapter = ResidualWTConvAdapter(base, kernel_size=3, levels=1)
        inputs = torch.randn(2, 8, 17, 19)
        expected = base(inputs)
        actual = adapter(inputs)
        self.assertTrue(torch.equal(actual, expected))

    def test_wavelet_branch_preserves_odd_spatial_shape(self) -> None:
        layer = WTConv2d(4, 4, kernel_size=5, levels=2)
        output = layer(torch.randn(1, 4, 31, 29))
        self.assertEqual(output.shape, (1, 4, 31, 29))

    def test_channel_change_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            WTConv2d(4, 8)

    def test_efficientad_student_contains_trainable_adapter(self) -> None:
        model = EfficientAdWTConvConv3(
            imagenet_dir=Path("/tmp/unused-imagenette"),
            evaluator=False,
            visualizer=False,
        )
        output = model.model.student(torch.randn(1, 3, 64, 64))
        self.assertEqual(output.shape, (1, 768, 8, 8))
        residual_scale = model.model.student.conv3.residual_scale
        student_parameters = {
            id(parameter) for parameter in model.model.student.parameters()
        }
        self.assertIn(id(residual_scale), student_parameters)


if __name__ == "__main__":
    unittest.main()
