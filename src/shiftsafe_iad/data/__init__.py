"""Dataset adapters for ShiftSafe-IAD."""

from pathlib import Path

from .aebad import (
    CONDITIONS as AEBAD_S_CONDITIONS,
    AeBADSDomain,
    build_aebad_s_folder,
    prepare_aebad_s_clean_view,
    resolve_aebad_s_domain,
)
from .mvtec_ad2 import MVTecAD2Domain, build_mvtec_ad2_folder, resolve_mvtec_ad2_domain
from .robustad import RobustADDomain
from .robustad import build_anomalib_folder as build_robustad_folder
from .robustad import resolve_domain as resolve_robustad_domain

# AeBAD-S is exposed as one more "category" so the RobustAD training, export,
# and calibration scripts run unchanged on it: shift 0 is the "same" condition
# (source test) and shifts 1-3 are the background, illumination, and view
# conditions.
AEBAD_S_CATEGORY = "aebad_s"


def resolve_domain(root: str | Path, category: str, shift: int) -> RobustADDomain | AeBADSDomain:
    """Resolve source-train and target-test paths for a RobustAD or AeBAD-S shift."""

    if category == AEBAD_S_CATEGORY:
        if not 0 <= shift < len(AEBAD_S_CONDITIONS):
            raise ValueError(f"Shift {shift} is invalid for {category}")
        return resolve_aebad_s_domain(root, AEBAD_S_CONDITIONS[shift])
    return resolve_robustad_domain(root, category, shift)


def build_anomalib_folder(root: str | Path, category: str, shift: int, **kwargs):
    """Build the Anomalib Folder DataModule for a RobustAD or AeBAD-S shift."""

    if category == AEBAD_S_CATEGORY:
        if not 0 <= shift < len(AEBAD_S_CONDITIONS):
            raise ValueError(f"Shift {shift} is invalid for {category}")
        return build_aebad_s_folder(root, AEBAD_S_CONDITIONS[shift], **kwargs)
    return build_robustad_folder(root, category, shift, **kwargs)


__all__ = [
    "AEBAD_S_CATEGORY",
    "AEBAD_S_CONDITIONS",
    "AeBADSDomain",
    "MVTecAD2Domain",
    "RobustADDomain",
    "build_aebad_s_folder",
    "build_anomalib_folder",
    "build_mvtec_ad2_folder",
    "prepare_aebad_s_clean_view",
    "resolve_aebad_s_domain",
    "resolve_domain",
    "resolve_mvtec_ad2_domain",
]
