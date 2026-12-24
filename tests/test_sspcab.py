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
    from shiftsafe_iad.models.efficientad_sspcab import (  # noqa: E402
        EfficientAdSSPCABConv3,
        StudentSSPCABConv3,
    )


@unittest.skipUnless(torch is not None, "Remote training dependencies required")
class SSPCABTest(unittest.TestCase):
    def test_replacement_matches_unpadded_conv3_shape(self) -> None:
        layer = StudentSSPCABConv3(channels=8, reduction_ratio=4)
        output = layer(torch.randn(2, 8, 17, 19))
        self.assertEqual(output.shape, (2, 8, 15, 17))

    def test_masked_center_does_not_leak_to_same_location(self) -> None:
        layer = StudentSSPCABConv3(
            channels=8,
            reduction_ratio=4,
            spatial_crop=0,
        )
        with torch.no_grad():
            for convolution in (
                layer.block.masked_conv1,
                layer.block.masked_conv2,
                layer.block.masked_conv3,
                layer.block.masked_conv4,
            ):
                convolution.weight.fill_(1.0)
                convolution.bias.zero_()
            layer.block.attention_module.fc1.weight.zero_()
            layer.block.attention_module.fc1.bias.zero_()
            layer.block.attention_module.fc2.weight.zero_()
            layer.block.attention_module.fc2.bias.zero_()

        base = torch.zeros(1, 8, 9, 9)
        changed = base.clone()
        changed[..., 4, 4] = 1.0
        base_output = layer(base)
        changed_output = layer(changed)
        self.assertTrue(
            torch.equal(base_output[..., 4, 4], changed_output[..., 4, 4])
        )

    def test_auxiliary_loss_backpropagates_through_sspcab(self) -> None:
        layer = StudentSSPCABConv3(channels=8, reduction_ratio=4)
        inputs = torch.randn(1, 8, 11, 11, requires_grad=True)
        layer(inputs)
        prediction, target = layer.prediction_pair()
        loss = torch.nn.functional.mse_loss(prediction, target)
        loss.backward()
        self.assertIsNotNone(layer.block.masked_conv1.weight.grad)
        self.assertGreater(float(layer.block.masked_conv1.weight.grad.norm()), 0.0)
        self.assertIsNotNone(inputs.grad)

    def test_efficientad_student_output_contract_is_preserved(self) -> None:
        model = EfficientAdSSPCABConv3(
            imagenet_dir=Path("/tmp/unused-imagenette"),
            evaluator=False,
            visualizer=False,
        )
        output = model.model.student(torch.randn(1, 3, 64, 64))
        self.assertEqual(output.shape, (1, 768, 8, 8))
        self.assertIsInstance(model.model.student.conv3, StudentSSPCABConv3)
        self.assertEqual(model.sspcab_lambda, 0.1)


if __name__ == "__main__":
    unittest.main()
