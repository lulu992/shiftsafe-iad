"""SSPCAB replacement for the EfficientAD-S student penultimate layer."""

from __future__ import annotations

from typing import Any

import torch
from torch import nn
from torch.nn import functional as F

from anomalib.models import EfficientAd
from anomalib.models.components.layers import SSPCAB


class StudentSSPCABConv3(nn.Module):
    """Replace an unpadded 3x3 conv while preserving its spatial contract."""

    def __init__(
        self,
        channels: int,
        kernel_size: int = 1,
        dilation: int = 1,
        reduction_ratio: int = 8,
        spatial_crop: int = 1,
    ) -> None:
        super().__init__()
        if channels <= 0:
            raise ValueError("channels must be positive.")
        if kernel_size <= 0:
            raise ValueError("kernel_size must be positive.")
        if dilation <= 0:
            raise ValueError("dilation must be positive.")
        if not 0 < reduction_ratio <= channels:
            raise ValueError("reduction_ratio must be in [1, channels].")
        if spatial_crop < 0:
            raise ValueError("spatial_crop must be non-negative.")

        self.block = SSPCAB(
            in_channels=channels,
            kernel_size=kernel_size,
            dilation=dilation,
            reduction_ratio=reduction_ratio,
        )
        self.spatial_crop = spatial_crop
        self._prediction_input: torch.Tensor | None = None
        self._prediction_output: torch.Tensor | None = None

    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        prediction = self.block(inputs)
        if self.training:
            self._prediction_input = inputs
            self._prediction_output = prediction
        else:
            self._prediction_input = None
            self._prediction_output = None

        if self.spatial_crop == 0:
            return prediction
        crop = self.spatial_crop
        if min(prediction.shape[-2:]) <= 2 * crop:
            raise ValueError("SSPCAB feature map is too small for spatial crop.")
        return prediction[..., crop:-crop, crop:-crop]

    def prediction_pair(self) -> tuple[torch.Tensor, torch.Tensor]:
        """Return the most recent full-resolution prediction and target."""
        if self._prediction_input is None or self._prediction_output is None:
            raise RuntimeError("No training-mode SSPCAB prediction is available.")
        return self._prediction_output, self._prediction_input


class EfficientAdSSPCABConv3(EfficientAd):
    """EfficientAD-S with SSPCAB replacing the student's penultimate conv."""

    def __init__(
        self,
        *args: Any,
        sspcab_kernel_size: int = 1,
        sspcab_dilation: int = 1,
        sspcab_reduction_ratio: int = 8,
        sspcab_lambda: float = 0.1,
        **kwargs: Any,
    ) -> None:
        super().__init__(*args, **kwargs)
        if sspcab_lambda < 0:
            raise ValueError("sspcab_lambda must be non-negative.")

        student = self.model.student
        if not hasattr(student, "conv3") or not isinstance(
            student.conv3,
            nn.Conv2d,
        ):
            raise TypeError("EfficientAD student conv3 is not a Conv2d layer.")
        conv3 = student.conv3
        if (
            conv3.in_channels != conv3.out_channels
            or conv3.kernel_size != (3, 3)
            or conv3.stride != (1, 1)
            or conv3.padding != (0, 0)
        ):
            raise TypeError("Unexpected EfficientAD-S student conv3 contract.")

        student.conv3 = StudentSSPCABConv3(
            channels=conv3.in_channels,
            kernel_size=sspcab_kernel_size,
            dilation=sspcab_dilation,
            reduction_ratio=sspcab_reduction_ratio,
            spatial_crop=1,
        )
        self.sspcab_kernel_size = sspcab_kernel_size
        self.sspcab_dilation = sspcab_dilation
        self.sspcab_reduction_ratio = sspcab_reduction_ratio
        self.sspcab_lambda = sspcab_lambda

    @property
    def sspcab_layer(self) -> StudentSSPCABConv3:
        layer = self.model.student.conv3
        if not isinstance(layer, StudentSSPCABConv3):
            raise TypeError("EfficientAD student conv3 is no longer SSPCAB.")
        return layer

    def sspcab_reconstruction_loss(self) -> torch.Tensor:
        prediction, target = self.sspcab_layer.prediction_pair()
        return F.mse_loss(prediction, target)

    def training_step(self, batch: Any, *args: Any, **kwargs: Any) -> dict[str, torch.Tensor]:
        """Add the SSPCAB feature-prediction objective to EfficientAD losses."""
        del args, kwargs
        try:
            batch_imagenet = next(self.imagenet_iterator)[0].to(self.device)
        except StopIteration:
            self.imagenet_iterator = iter(self.imagenet_loader)
            batch_imagenet = next(self.imagenet_iterator)[0].to(self.device)

        loss_st, loss_ae, loss_stae = self.model(
            batch=batch.image,
            batch_imagenet=batch_imagenet,
        )
        loss_sspcab = self.sspcab_reconstruction_loss()
        loss = loss_st + loss_ae + loss_stae + self.sspcab_lambda * loss_sspcab

        self.log("train_st", loss_st.item(), on_epoch=True, prog_bar=True, logger=True)
        self.log("train_ae", loss_ae.item(), on_epoch=True, prog_bar=True, logger=True)
        self.log("train_stae", loss_stae.item(), on_epoch=True, prog_bar=True, logger=True)
        self.log(
            "train_sspcab",
            loss_sspcab.item(),
            on_epoch=True,
            prog_bar=True,
            logger=True,
        )
        self.log("train_loss", loss.item(), on_epoch=True, prog_bar=True, logger=True)
        return {"loss": loss}
