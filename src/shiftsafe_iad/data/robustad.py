"""RobustAD layout resolution and Anomalib adapter."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


_CATEGORIES = {
    "metal_parts": {
        "directory": "MetalParts",
        "prefix": "metal_parts",
        "shifts": 7,
        "has_masks": True,
    },
    "pcb": {
        "directory": "PCB",
        "prefix": "pcb",
        "shifts": 6,
        "has_masks": True,
    },
    "piled_bags": {
        "directory": "PiledBags",
        "prefix": "piled_bags",
        "shifts": 6,
        "has_masks": False,
    },
}


@dataclass(frozen=True)
class RobustADDomain:
    """Resolved paths for one RobustAD object and target shift."""

    category: str
    shift: int
    train_normal: Path
    test_normal: Path
    test_abnormal: Path
    mask_dir: Path | None

    def validate(self, *, require_images: bool = False) -> None:
        required = [self.train_normal, self.test_normal, self.test_abnormal]
        if self.mask_dir is not None:
            required.append(self.mask_dir)
        missing = [str(path) for path in required if not path.is_dir()]
        if missing:
            raise FileNotFoundError(f"Missing RobustAD directories: {missing}")
        if require_images:
            empty = [str(path) for path in required if not any(path.iterdir())]
            if empty:
                raise FileNotFoundError(f"Empty RobustAD directories: {empty}")


def resolve_domain(root: str | Path, category: str, shift: int) -> RobustADDomain:
    """Resolve the source-train and target-test paths for a domain shift."""

    if category not in _CATEGORIES:
        choices = ", ".join(sorted(_CATEGORIES))
        raise ValueError(f"Unknown category {category!r}; choose one of: {choices}")
    metadata = _CATEGORIES[category]
    shift_count = int(metadata["shifts"])
    if shift < 0 or shift >= shift_count:
        raise ValueError(
            f"Shift {shift} is invalid for {category}; expected 0..{shift_count - 1}"
        )

    category_root = Path(root).expanduser().resolve() / str(metadata["directory"])
    prefix = str(metadata["prefix"])
    train_root = category_root / f"{prefix}_data_dir_train"
    test_root = category_root / f"{prefix}_data_dir_test{shift}"
    mask_dir = test_root / "masks" if bool(metadata["has_masks"]) else None
    return RobustADDomain(
        category=category,
        shift=shift,
        train_normal=train_root / "normal",
        test_normal=test_root / "normal",
        test_abnormal=test_root / "anomaly",
        mask_dir=mask_dir,
    )


def build_anomalib_folder(
    root: str | Path,
    category: str,
    shift: int,
    *,
    train_batch_size: int = 1,
    eval_batch_size: int = 1,
    num_workers: int = 4,
    seed: int = 42,
    val_split_mode: str = "none",
    val_split_ratio: float = 0.1,
):
    """Build an Anomalib Folder DataModule without importing it locally."""

    from anomalib.data import Folder

    domain = resolve_domain(root, category, shift)
    domain.validate(require_images=True)
    return Folder(
        name=f"robustad_{category}_shift{shift}",
        normal_dir=domain.train_normal,
        normal_test_dir=domain.test_normal,
        abnormal_dir=domain.test_abnormal,
        mask_dir=domain.mask_dir,
        train_batch_size=train_batch_size,
        eval_batch_size=eval_batch_size,
        num_workers=num_workers,
        test_split_mode="from_dir",
        val_split_mode=val_split_mode,
        val_split_ratio=val_split_ratio,
        seed=seed,
    )
