"""MVTec AD 2 public-test layout resolution and Anomalib adapter."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff")
CATEGORIES = (
    "can",
    "fabric",
    "fruit_jelly",
    "rice",
    "sheet_metal",
    "vial",
    "wallplugs",
    "walnuts",
)


@dataclass(frozen=True)
class MVTecAD2Domain:
    """Resolved paths for one MVTec AD 2 public-test category."""

    category: str
    train_normal: Path
    validation_normal: Path
    test_normal: Path
    test_abnormal: Path
    mask_dir: Path

    def validate(self, *, require_images: bool = False) -> None:
        required = [
            self.train_normal,
            self.validation_normal,
            self.test_normal,
            self.test_abnormal,
            self.mask_dir,
        ]
        missing = [str(path) for path in required if not path.is_dir()]
        if missing:
            raise FileNotFoundError(f"Missing MVTec AD 2 directories: {missing}")
        if require_images:
            empty = [
                str(path)
                for path in required
                if not any(
                    item.is_file() and item.suffix.lower() in IMAGE_EXTENSIONS
                    for item in path.rglob("*")
                )
            ]
            if empty:
                raise FileNotFoundError(f"Empty MVTec AD 2 image directories: {empty}")


def _resolve_mvtec_ad2_root(root: str | Path) -> Path:
    root_path = Path(root).expanduser().resolve()
    candidates = (
        root_path / "content" / "mvtec_ad_2",
        root_path / "mvtec_ad_2",
    )
    for candidate in candidates:
        if candidate.is_dir():
            return candidate
    return candidates[0]


def resolve_mvtec_ad2_domain(root: str | Path, category: str) -> MVTecAD2Domain:
    """Resolve the train and public-test paths for one MVTec AD 2 category."""

    if category not in CATEGORIES:
        choices = ", ".join(CATEGORIES)
        raise ValueError(f"Unknown MVTec AD 2 category {category!r}; choose: {choices}")
    category_root = _resolve_mvtec_ad2_root(root) / category
    return MVTecAD2Domain(
        category=category,
        train_normal=category_root / "train" / "good",
        validation_normal=category_root / "validation" / "good",
        test_normal=category_root / "test_public" / "good",
        test_abnormal=category_root / "test_public" / "bad",
        mask_dir=category_root / "test_public" / "ground_truth",
    )


def build_mvtec_ad2_folder(
    root: str | Path,
    category: str,
    *,
    include_masks: bool = True,
    train_batch_size: int = 1,
    eval_batch_size: int = 1,
    num_workers: int = 4,
    seed: int = 42,
    val_split_mode: str = "from_train",
    val_split_ratio: float = 0.2,
):
    """Build an Anomalib Folder DataModule for MVTec AD 2 public test data."""

    from anomalib.data import Folder

    domain = resolve_mvtec_ad2_domain(root, category)
    domain.validate(require_images=True)
    return Folder(
        name=f"mvtec_ad2_{category}",
        normal_dir=domain.train_normal,
        normal_test_dir=domain.test_normal,
        abnormal_dir=domain.test_abnormal,
        mask_dir=domain.mask_dir if include_masks else None,
        extensions=IMAGE_EXTENSIONS,
        train_batch_size=train_batch_size,
        eval_batch_size=eval_batch_size,
        num_workers=num_workers,
        test_split_mode="from_dir",
        val_split_mode=val_split_mode,
        val_split_ratio=val_split_ratio,
        seed=seed,
    )
