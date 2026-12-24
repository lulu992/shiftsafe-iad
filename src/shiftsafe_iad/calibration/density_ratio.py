"""Cross-fitted density ratios and local source-support diagnostics."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class DensityRatioResult:
    source_weights: np.ndarray
    target_weights: np.ndarray
    domain_auc: float
    probability_min: float
    probability_max: float


@dataclass(frozen=True)
class LocalSupportResult:
    target_distance: np.ndarray
    source_distance: np.ndarray
    threshold: float
    supported: np.ndarray


def _feature_matrix(features: np.ndarray, name: str) -> np.ndarray:
    matrix = np.asarray(features, dtype=np.float64)
    if matrix.ndim != 2 or not len(matrix):
        raise ValueError(f"{name} must be a non-empty 2D matrix.")
    if not np.isfinite(matrix).all():
        raise ValueError(f"{name} must contain only finite values.")
    return matrix


def crossfit_density_ratio(
    source_features: np.ndarray,
    target_features: np.ndarray,
    *,
    target_reference_mask: np.ndarray | None = None,
    n_splits: int = 5,
    pca_components: int = 32,
    weight_clip: tuple[float, float] = (0.05, 20.0),
    random_state: int = 42,
) -> DensityRatioResult:
    """Estimate p_target(x)/p_source(x) with out-of-fold domain prediction."""

    from sklearn.decomposition import PCA
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import StratifiedKFold
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    source = _feature_matrix(source_features, "source_features")
    target = _feature_matrix(target_features, "target_features")
    if source.shape[1] != target.shape[1]:
        raise ValueError("Source and target feature dimensions must match.")
    if n_splits < 2 or min(len(source), len(target)) < n_splits:
        raise ValueError("Each domain must contain at least n_splits samples.")
    clip_low, clip_high = weight_clip
    if not 0 < clip_low < clip_high:
        raise ValueError("weight_clip must be positive and increasing.")

    if target_reference_mask is None:
        reference_mask = np.ones(len(target), dtype=bool)
    else:
        reference_mask = np.asarray(target_reference_mask, dtype=bool).reshape(-1)
        if len(reference_mask) != len(target):
            raise ValueError("target_reference_mask must match target_features.")
    target_reference = target[reference_mask]
    if len(target_reference) < n_splits:
        raise ValueError("Target reference pool must contain at least n_splits samples.")

    features = np.concatenate((source, target_reference), axis=0)
    labels = np.concatenate(
        (
            np.zeros(len(source), dtype=np.int8),
            np.ones(len(target_reference), dtype=np.int8),
        )
    )
    probabilities = np.empty(len(features), dtype=np.float64)
    excluded_target = ~reference_mask
    excluded_probabilities = np.zeros(int(excluded_target.sum()), dtype=np.float64)
    splitter = StratifiedKFold(
        n_splits=n_splits,
        shuffle=True,
        random_state=random_state,
    )
    for train_index, heldout_index in splitter.split(features, labels):
        component_count = min(
            pca_components,
            features.shape[1],
            len(train_index) - 2,
        )
        pipeline = make_pipeline(
            StandardScaler(),
            PCA(n_components=component_count, random_state=random_state),
            LogisticRegression(C=1.0, max_iter=2000, random_state=random_state),
        )
        pipeline.fit(features[train_index], labels[train_index])
        probabilities[heldout_index] = pipeline.predict_proba(
            features[heldout_index]
        )[:, 1]
        if excluded_target.any():
            excluded_probabilities += pipeline.predict_proba(target[excluded_target])[
                :, 1
            ]

    target_probabilities = np.empty(len(target), dtype=np.float64)
    target_probabilities[reference_mask] = probabilities[len(source) :]
    if excluded_target.any():
        target_probabilities[excluded_target] = excluded_probabilities / n_splits

    epsilon = 1e-6
    probabilities = np.clip(probabilities, epsilon, 1 - epsilon)
    target_probabilities = np.clip(target_probabilities, epsilon, 1 - epsilon)
    empirical_prior_correction = len(source) / len(target_reference)
    source_weights = (
        probabilities[: len(source)]
        / (1 - probabilities[: len(source)])
        * empirical_prior_correction
    )
    target_weights = (
        target_probabilities
        / (1 - target_probabilities)
        * empirical_prior_correction
    )
    source_weights = np.clip(source_weights, clip_low, clip_high)
    target_weights = np.clip(target_weights, clip_low, clip_high)
    stabilization = float(source_weights.mean())
    source_weights = source_weights / stabilization
    target_weights = target_weights / stabilization
    return DensityRatioResult(
        source_weights=source_weights.astype(np.float64),
        target_weights=target_weights.astype(np.float64),
        domain_auc=float(roc_auc_score(labels, probabilities)),
        probability_min=float(
            min(probabilities[: len(source)].min(), target_probabilities.min())
        ),
        probability_max=float(
            max(probabilities[: len(source)].max(), target_probabilities.max())
        ),
    )


def local_source_support(
    source_features: np.ndarray,
    target_features: np.ndarray,
    *,
    neighbors: int = 5,
    pca_components: int = 32,
    support_quantile: float = 0.95,
) -> LocalSupportResult:
    """Gate target points beyond a source-only nearest-neighbor envelope."""

    from sklearn.decomposition import PCA
    from sklearn.neighbors import NearestNeighbors
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    source = _feature_matrix(source_features, "source_features")
    target = _feature_matrix(target_features, "target_features")
    if source.shape[1] != target.shape[1]:
        raise ValueError("Source and target feature dimensions must match.")
    if not 0 < support_quantile < 1:
        raise ValueError("support_quantile must be between 0 and 1.")
    if not 1 <= neighbors < len(source):
        raise ValueError("neighbors must be positive and smaller than source size.")

    component_count = min(pca_components, source.shape[1], len(source) - 1)
    transform = make_pipeline(
        StandardScaler(),
        PCA(n_components=component_count, random_state=0),
    )
    source_projected = transform.fit_transform(source)
    target_projected = transform.transform(target)
    index = NearestNeighbors(n_neighbors=neighbors + 1).fit(source_projected)
    source_distances = index.kneighbors(source_projected, return_distance=True)[0][
        :, 1:
    ].mean(axis=1)
    target_distances = index.kneighbors(
        target_projected,
        n_neighbors=neighbors,
        return_distance=True,
    )[0].mean(axis=1)
    threshold = float(np.quantile(source_distances, support_quantile))
    return LocalSupportResult(
        target_distance=target_distances,
        source_distance=source_distances,
        threshold=threshold,
        supported=target_distances <= threshold,
    )
