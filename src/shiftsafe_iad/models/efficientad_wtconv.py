"""WTConv residual adapter for the EfficientAD-S student network.

The WTConv core is adapted from BGU-CS-VIL/WTConv (ECCV 2024), released
under the MIT License. See ``THIRD_PARTY_NOTICES.md`` for provenance.
"""

from __future__ import annotations

from typing import Any

import pywt
import torch
from torch import nn
import torch.nn.functional as F

from anomalib.models import EfficientAd


def create_wavelet_filters(
    wavelet: str,
    channels: int,
    dtype: torch.dtype = torch.float32,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Create fixed depthwise decomposition and reconstruction filters."""

    wave = pywt.Wavelet(wavelet)
    dec_hi = torch.tensor(wave.dec_hi[::-1], dtype=dtype)
    dec_lo = torch.tensor(wave.dec_lo[::-1], dtype=dtype)
    decomposition = torch.stack(
        (
            dec_lo[:, None] * dec_lo[None, :],
            dec_lo[:, None] * dec_hi[None, :],
            dec_hi[:, None] * dec_lo[None, :],
            dec_hi[:, None] * dec_hi[None, :],
        )
    )
    decomposition = decomposition[:, None].repeat(channels, 1, 1, 1)

    rec_hi = torch.tensor(wave.rec_hi, dtype=dtype)
    rec_lo = torch.tensor(wave.rec_lo, dtype=dtype)
    reconstruction = torch.stack(
        (
            rec_lo[:, None] * rec_lo[None, :],
            rec_lo[:, None] * rec_hi[None, :],
            rec_hi[:, None] * rec_lo[None, :],
            rec_hi[:, None] * rec_hi[None, :],
        )
    )
    reconstruction = reconstruction[:, None].repeat(channels, 1, 1, 1)
    return decomposition, reconstruction


def wavelet_transform(
    inputs: torch.Tensor,
    filters: torch.Tensor,
) -> torch.Tensor:
    """Apply one level of a fixed 2D wavelet transform."""

    batch, channels, height, width = inputs.shape
    padding = (filters.shape[2] // 2 - 1, filters.shape[3] // 2 - 1)
    transformed = F.conv2d(
        inputs,
        filters,
        stride=2,
        groups=channels,
        padding=padding,
    )
    return transformed.reshape(batch, channels, 4, height // 2, width // 2)


def inverse_wavelet_transform(
    inputs: torch.Tensor,
    filters: torch.Tensor,
) -> torch.Tensor:
    """Invert one level of a fixed 2D wavelet transform."""

    batch, channels, _, height, width = inputs.shape
    padding = (filters.shape[2] // 2 - 1, filters.shape[3] // 2 - 1)
    flattened = inputs.reshape(batch, channels * 4, height, width)
    return F.conv_transpose2d(
        flattened,
        filters,
        stride=2,
        groups=channels,
        padding=padding,
    )


class Scale(nn.Module):
    """Learnable channel-wise scale used by the reference WTConv design."""

    def __init__(self, channels: int, initial_value: float) -> None:
        super().__init__()
        self.weight = nn.Parameter(
            torch.full((1, channels, 1, 1), initial_value)
        )

    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        return self.weight * inputs


class WTConv2d(nn.Module):
    """Depthwise multi-level wavelet convolution from Finder et al. (2024)."""

    def __init__(
        self,
        in_channels: int,
        out_channels: int,
        kernel_size: int = 5,
        levels: int = 1,
        wavelet: str = "db1",
    ) -> None:
        super().__init__()
        if in_channels != out_channels:
            raise ValueError("WTConv requires equal input and output channels.")
        if levels <= 0:
            raise ValueError("WTConv levels must be positive.")
        if kernel_size <= 0 or kernel_size % 2 == 0:
            raise ValueError("WTConv kernel size must be a positive odd number.")

        self.channels = in_channels
        self.levels = levels
        decomposition, reconstruction = create_wavelet_filters(
            wavelet,
            in_channels,
        )
        self.register_buffer("decomposition_filter", decomposition)
        self.register_buffer("reconstruction_filter", reconstruction)

        self.base_conv = nn.Conv2d(
            in_channels,
            in_channels,
            kernel_size,
            padding="same",
            groups=in_channels,
        )
        self.base_scale = Scale(in_channels, initial_value=1.0)
        self.wavelet_convs = nn.ModuleList(
            nn.Conv2d(
                in_channels * 4,
                in_channels * 4,
                kernel_size,
                padding="same",
                groups=in_channels * 4,
                bias=False,
            )
            for _ in range(levels)
        )
        self.wavelet_scales = nn.ModuleList(
            Scale(in_channels * 4, initial_value=0.1)
            for _ in range(levels)
        )

    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        low_frequency = inputs
        low_levels: list[torch.Tensor] = []
        high_levels: list[torch.Tensor] = []
        input_shapes: list[torch.Size] = []

        for wavelet_conv, wavelet_scale in zip(
            self.wavelet_convs,
            self.wavelet_scales,
            strict=True,
        ):
            input_shapes.append(low_frequency.shape)
            height, width = low_frequency.shape[-2:]
            if height % 2 or width % 2:
                low_frequency = F.pad(
                    low_frequency,
                    (0, width % 2, 0, height % 2),
                )
            transformed = wavelet_transform(
                low_frequency,
                self.decomposition_filter,
            )
            low_frequency = transformed[:, :, 0]
            shape = transformed.shape
            filtered = transformed.reshape(
                shape[0],
                shape[1] * 4,
                shape[3],
                shape[4],
            )
            filtered = wavelet_scale(wavelet_conv(filtered)).reshape(shape)
            low_levels.append(filtered[:, :, 0])
            high_levels.append(filtered[:, :, 1:4])

        reconstructed: torch.Tensor | int = 0
        for level in range(self.levels - 1, -1, -1):
            current_low = low_levels[level] + reconstructed
            transformed = torch.cat(
                (current_low.unsqueeze(2), high_levels[level]),
                dim=2,
            )
            reconstructed = inverse_wavelet_transform(
                transformed,
                self.reconstruction_filter,
            )
            height, width = input_shapes[level][-2:]
            reconstructed = reconstructed[:, :, :height, :width]

        base = self.base_scale(self.base_conv(inputs))
        return base + reconstructed


class ResidualWTConvAdapter(nn.Module):
    """Wrap a same-channel convolution with a zero-start WTConv residual."""

    def __init__(
        self,
        base_conv: nn.Conv2d,
        kernel_size: int = 5,
        levels: int = 1,
    ) -> None:
        super().__init__()
        if base_conv.in_channels != base_conv.out_channels:
            raise ValueError("Residual WTConv requires a same-channel base layer.")
        self.base_conv = base_conv
        self.wavelet = WTConv2d(
            base_conv.out_channels,
            base_conv.out_channels,
            kernel_size=kernel_size,
            levels=levels,
        )
        self.residual_scale = nn.Parameter(torch.zeros(()))

    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        base = self.base_conv(inputs)
        residual = self.wavelet(F.relu(base))
        return base + self.residual_scale * residual


class EfficientAdWTConvConv3(EfficientAd):
    """EfficientAD-S with one WTConv residual on the student's conv3 stage."""

    def __init__(
        self,
        *args: Any,
        wtconv_kernel_size: int = 5,
        wtconv_levels: int = 1,
        **kwargs: Any,
    ) -> None:
        super().__init__(*args, **kwargs)
        student = self.model.student
        if not hasattr(student, "conv3") or not isinstance(
            student.conv3,
            nn.Conv2d,
        ):
            raise TypeError("EfficientAD student conv3 is not a Conv2d layer.")
        student.conv3 = ResidualWTConvAdapter(
            student.conv3,
            kernel_size=wtconv_kernel_size,
            levels=wtconv_levels,
        )
        self.wtconv_kernel_size = wtconv_kernel_size
        self.wtconv_levels = wtconv_levels
