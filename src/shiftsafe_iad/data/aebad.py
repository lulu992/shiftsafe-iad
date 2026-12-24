"""AeBAD-S layout resolution and Anomalib adapter."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff")
CONDITIONS = ("same", "background", "illumination", "view")
DEFECT_TYPES = ("ablation", "breakdown", "fracture", "groove")
TRAIN_DOMAINS = ("background", "illumination", "view")


@dataclass(frozen=True)
class AeBADSDomain:
    """Resolved paths for one AeBAD-S evaluation condition."""

    condition: str
    train_normal: tuple[Path, ...]
    test_normal: Path
    test_abnormal: tuple[Path, ...]
    mask_dir: tuple[Path, ...]

    def validate(self, *, require_images: bool = False) -> None:
        required = [*self.train_normal, self.test_normal, *self.test_abnormal]
        required.extend(self.mask_dir)
        missing = [str(path) for path in required if not path.is_dir()]
        if missing:
            raise FileNotFoundError(f"Missing AeBAD-S directories: {missing}")
        if require_images:
            empty = [
                str(path)
                for path in required
                if not any(
                    item.is_file() and item.suffix.lower() in IMAGE_EXTENSIONS
                    for item in path.iterdir()
                )
            ]
            if empty:
                raise FileNotFoundError(f"Empty AeBAD-S image directories: {empty}")


def resolve_aebad_s_domain(root: str | Path, condition: str) -> AeBADSDomain:
    """Resolve the train and test paths for one AeBAD-S condition."""

    if condition not in CONDITIONS:
        choices = ", ".join(CONDITIONS)
        raise ValueError(f"Unknown AeBAD-S condition {condition!r}; choose: {choices}")

    dataset_root = _resolve_aebad_s_root(root)

    return AeBADSDomain(
        condition=condition,
        train_normal=tuple(
            dataset_root / "train" / "good" / domain for domain in TRAIN_DOMAINS
        ),
        test_normal=dataset_root / "test" / "good" / condition,
        test_abnormal=tuple(
            dataset_root / "test" / defect / condition for defect in DEFECT_TYPES
        ),
        mask_dir=tuple(
            dataset_root / "ground_truth" / defect / condition
            for defect in DEFECT_TYPES
        ),
    )


def _resolve_aebad_s_root(root: str | Path) -> Path:
    root_path = Path(root).expanduser().resolve()
    candidates = (
        root_path / "clean-aebad-s" / "AeBAD_S",
        root_path / ".clean-aebad-s" / "AeBAD_S",
        root_path / "content" / "AeBAD" / "AeBAD_S",
        root_path / "AeBAD" / "AeBAD_S",
        root_path / "AeBAD_S",
    )
    for candidate in candidates:
        if candidate.is_dir():
            return candidate
    return root_path / "content" / "AeBAD" / "AeBAD_S"


def prepare_aebad_s_clean_view(root: str | Path) -> Path:
    """Create a symlink-only AeBAD-S view that excludes macOS metadata files."""

    root_path = Path(root).expanduser().resolve()
    original_root = root_path / "content" / "AeBAD" / "AeBAD_S"
    if not original_root.is_dir() and (root_path / "AeBAD" / "AeBAD_S").is_dir():
        original_root = root_path / "AeBAD" / "AeBAD_S"
    if not original_root.is_dir() and (root_path / "AeBAD_S").is_dir():
        original_root = root_path / "AeBAD_S"
    if not original_root.is_dir():
        raise FileNotFoundError(f"AeBAD-S source root is missing: {original_root}")

    clean_root = root_path / "clean-aebad-s" / "AeBAD_S"
    for source in original_root.rglob("*"):
        relative = source.relative_to(original_root)
        if any(part.startswith(".") for part in relative.parts):
            continue
        target = clean_root / relative
        if source.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        if source.suffix.lower() not in IMAGE_EXTENSIONS:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() or target.is_symlink():
            continue
        target.symlink_to(source)
    return clean_root


def build_aebad_s_folder(
    root: str | Path,
    condition: str,
    *,
    include_masks: bool = True,
    train_batch_size: int = 1,
    eval_batch_size: int = 1,
    num_workers: int = 4,
    seed: int = 42,
    val_split_mode: str = "from_train",
    val_split_ratio: float = 0.2,
):
    """Build an Anomalib Folder DataModule for AeBAD-S."""

    from anomalib.data import Folder

    prepare_aebad_s_clean_view(root)
    domain = resolve_aebad_s_domain(root, condition)
    domain.validate(require_images=True)
    return Folder(
        name=f"aebad_s_{condition}",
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
