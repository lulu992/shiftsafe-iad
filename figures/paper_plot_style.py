"""Shared publication plotting style for ShiftSafe-IAD.

Figures are drawn at their final printed width (the IOP single-column text
block, 435.33 pt) so that no LaTeX rescaling shrinks the type, and they use the
manuscript's Latin Modern Roman face with STIX mathematics (Unicode-mapped, so
the PDF text layer of every symbol is correct).

Colour roles are fixed across the paper (Okabe-Ito hues; adjacent and
all-pairs colour-vision separation checked with the data-viz palette
validator):

* detectors: EfficientAD-S vermillion, PatchCore blue;
* review reasons: automatic green, resolution orange, global ESS sky blue,
  local support reddish purple, multiple reasons light grey;
* decision rules avoid the detector hues: the gated route is green, the
  ungated weighted randomized rule orange, and the remaining rules greys.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager


FIGURE_DIR = Path(__file__).resolve().parent
plt.style.use(FIGURE_DIR / "paper.mplstyle")

TEXT_WIDTH_IN = 435.32716 / 72.27

_LATIN_MODERN = Path.home() / ".TinyTeX/texmf-dist/fonts/opentype/public/lm"
for _name in ("lmroman10-regular.otf", "lmroman10-bold.otf", "lmroman10-italic.otf"):
    if (_LATIN_MODERN / _name).is_file():
        font_manager.fontManager.addfont(str(_LATIN_MODERN / _name))

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["Latin Modern Roman", "CMU Serif", "DejaVu Serif"],
        "mathtext.fontset": "stix",
        "axes.unicode_minus": True,
        # Embed TrueType rather than Type 3 fonts so that the PDF text layer maps
        # glyphs to Unicode (publisher typesetting and accessibility tools).
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    }
)

INK = "#1A1A1A"
INK_SECONDARY = "#4D4D4D"
INK_MUTED = "#808080"

COLORS = {
    "efficientad": "#D55E00",
    "patchcore": "#0072B2",
    "automatic": "#009E73",
    "resolution_only": "#E69F00",
    "ess_only": "#56B4E9",
    "support_only": "#CC79A7",
    "multiple": "#D9D9D9",
    "resolution": "#E69F00",
    "ess": "#56B4E9",
    "local_support": "#CC79A7",
    "gated": "#009E73",
    "ungated_randomized": "#E69F00",
    "rule_dark": "#4D4D4D",
    "rule_mid": "#8C8C8C",
    "rule_light": "#BDBDBD",
}
DETECTOR_COLORS = {"EfficientAD-S": COLORS["efficientad"], "PatchCore": COLORS["patchcore"]}
DETECTOR_MARKERS = {"EfficientAD-S": "o", "PatchCore": "s"}
CATEGORY_LABELS = {
    "metal_parts": "Metal parts",
    "pcb": "PCB",
    "piled_bags": "Piled bags",
    "aebad_s": "AeBAD-S",
}
# Named target conditions, read from the RobustAD (revision 82c642b) and AeBAD-S
# image file names; shift 0 is the source acquisition condition.
SHIFT_NAMES = {
    "metal_parts": {
        0: "Source", 1: "Ambient light", 2: "Position", 3: "Rotation",
        4: "Scale", 5: "Background 1", 6: "Background 2",
    },
    "pcb": {
        0: "Source", 1: "Lighting", 2: "White balance", 3: "Rotation",
        4: "Position", 5: "Shadow",
    },
    "piled_bags": {
        0: "Source", 1: "Lighting", 2: "Background", 3: "Position, rotation",
        4: "Scale", 5: "Shadow",
    },
    "aebad_s": {0: "Same", 1: "Background", 2: "Illumination", 3: "View"},
}


def panel_label(ax: plt.Axes, label: str, x: float = -0.02, y: float = 1.02) -> None:
    """Bold (a)/(b) label just above the upper-left corner of an axes."""
    ax.text(
        x,
        y,
        f"({label})",
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=plt.rcParams["axes.labelsize"] + 0.5,
        fontweight="bold",
        color=INK,
    )


def save_figure(fig: plt.Figure, stem: str, output_dir: Path) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    outputs = []
    for suffix in ("pdf", "svg", "png"):
        path = output_dir / f"{stem}.{suffix}"
        options = {"dpi": 600} if suffix == "png" else {}
        fig.savefig(path, **options)
        outputs.append(path)
    return outputs
