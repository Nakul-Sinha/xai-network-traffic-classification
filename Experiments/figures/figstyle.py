"""
Shared plotting style for the publication figures (main paper and supplementary).

Targets standard two-column publication graphics requirements:
  * final print size: single column 3.5 in, double column 7.16 in
  * text 8 pt at final size, sans-serif (Arial / Helvetica)
  * fonts embedded as TrueType (Type 42) in PDF and EPS, never Type 3
  * vector PDF + EPS, plus 600 dpi raster (PNG, LZW-compressed RGB TIFF)
  * no transparency (EPS cannot carry it), so every colour is opaque
  * colour is never the only channel: each series also has a marker / line style / hatch,
    so the figures stay readable in greyscale print
"""
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

SINGLE_COL = 3.5    # in
DOUBLE_COL = 7.16   # in
RASTER_DPI = 600

# Categorical slots, fixed order (validated for colour-vision deficiency).
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN = (
    "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300")
GREY = "#898781"
INK = "#0b0b0b"
INK2 = "#52514e"
GRID = "#e4e3df"

# Repository root (the directory that contains Experiments/); override with XAI_NTC_ROOT.
DEFAULT_RESULTS_ROOT = Path(os.environ.get(
    "XAI_NTC_ROOT", Path(__file__).resolve().parents[2]))

# Formats written by save() when none are given; make_figures.py --formats overrides it.
FORMATS = ("pdf", "png")


def apply_style():
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "Liberation Sans", "DejaVu Sans"],
        "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8,
        "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
        "mathtext.fontset": "custom", "mathtext.rm": "Arial",
        "mathtext.it": "Arial:italic", "mathtext.bf": "Arial:bold",
        "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": INK2,
        "xtick.color": INK2, "ytick.color": INK2,
        "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "xtick.major.size": 2.5, "ytick.major.size": 2.5,
        "xtick.minor.width": 0.4, "ytick.minor.width": 0.4,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.5,
        "axes.axisbelow": True,
        "lines.linewidth": 1.2, "lines.markersize": 4, "errorbar.capsize": 1.8,
        "hatch.linewidth": 0.6,
        "legend.frameon": False, "legend.handlelength": 2.0, "legend.columnspacing": 1.2,
        "legend.handletextpad": 0.5, "legend.borderaxespad": 0.2,
        "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",
        "figure.dpi": 100, "savefig.dpi": RASTER_DPI,
        "savefig.facecolor": "white", "figure.facecolor": "white",
        "figure.constrained_layout.use": True,
        "figure.constrained_layout.h_pad": 0.02, "figure.constrained_layout.w_pad": 0.02,
    })


def save(fig, outdir, stem, title, formats=None):
    """Write the figure at its exact authored size (no bbox cropping) in every format."""
    formats = formats or FORMATS
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    written = []
    if "pdf" in formats:
        p = outdir / f"{stem}.pdf"
        fig.savefig(p, metadata={"Title": title, "CreationDate": None})
        written.append(p)
    if "eps" in formats:
        p = outdir / f"{stem}.eps"
        fig.savefig(p, metadata={"Title": title})
        written.append(p)
    png = outdir / f"{stem}.png"
    if "png" in formats or "tif" in formats:
        fig.savefig(png, dpi=RASTER_DPI)
        if "png" in formats:
            written.append(png)
    if "tif" in formats:
        p = outdir / f"{stem}.tif"
        with Image.open(png) as im:
            im.convert("RGB").save(p, compression="tiff_lzw", dpi=(RASTER_DPI, RASTER_DPI))
        written.append(p)
        if "png" not in formats:
            png.unlink()
    plt.close(fig)
    return written
