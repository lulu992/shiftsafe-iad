"""Batch-size-one CrossNorm augmentation for EfficientAD."""

from __future__ import annotations

from typing import Any

import torch

from anomalib.models import EfficientAd


def instance_statistics(
    image: torch.Tensor,
    epsilon: float = 1e-5,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Calculate per-image, per-channel spatial mean and standard deviation."""

    if image.ndim != 4:
        raise ValueError("CrossNorm expects an NCHW tensor.")
    mean = image.mean(dim=(-2, -1), keepdim=True)
    variance = image.var(dim=(-2, -1), keepdim=True, unbiased=False)
    return mean, torch.sqrt(variance + epsilon)


def cross_normalize(content: torch.Tensor, style: torch.Tensor) -> torch.Tensor:
    """Replace content channel statistics with those from a style image."""

    if content.shape != style.shape:
        raise ValueError("CrossNorm content and style tensors must have equal shape.")
    content_mean, content_std = instance_statistics(content)
    style_mean, style_std = instance_statistics(style)
    return (content - content_mean) / content_std * style_std + style_mean


class EfficientAdCrossNormQueue(EfficientAd):
    """Apply CrossNorm using the preceding normal image as batch-one style."""

    def __init__(self, *args: Any, crossnorm_probability: float = 0.5, **kwargs: Any):
        if not 0 <= crossnorm_probability <= 1:
            raise ValueError("crossnorm_probability must be in [0, 1].")
        super().__init__(*args, **kwargs)
        self.crossnorm_probability = float(crossnorm_probability)
        self.register_buffer("_crossnorm_style", torch.empty(0), persistent=False)

    def training_step(self, batch: Any, *args: Any, **kwargs: Any) -> Any:
        current = batch.image
        if self._crossnorm_style.numel() and torch.rand((), device=current.device) < self.crossnorm_probability:
            batch = batch.update(
                image=cross_normalize(current, self._crossnorm_style)
            )
        self._crossnorm_style = current.detach()
        return super().training_step(batch, *args, **kwargs)
