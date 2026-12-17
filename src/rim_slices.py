"""Table slices: reflectance at one wavelength over each table's chromaticity square (log scale), one row per table.
A jump in the table shows as a ragged edge or a speck. Drawn up to SMAX (90 %) of the way from white to the spectral locus;
the rest fades to black (soft edge). Beyond 90 % the 2.1 / 2027 tables mix in each ray's pure locus spectrum (rim3.py), which at that ray's
wavelength shows as a bright spot inside the locus and a beam outside it. --rim draws up to the locus, --outside everything.
usage: rim_slices.py [out.png] [--rim | --outside]   (default figures/rim_slices.png)
env: SPEKTRA_LUTS (spektrafilm's data/luts/spectral_upsampling)"""
import os, sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import colour; from matplotlib.path import Path; from spektrafilm.utils import spectral_upsampling as su
args = [a for a in sys.argv[1:] if not a.startswith("--")]; OUTSIDE = "--outside" in sys.argv; SMAX = 1.0 if "--rim" in sys.argv else 0.9
V = os.environ["SPEKTRA_LUTS"] + "/"; out = args[0] if args else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "figures", "rim_slices.png")
TABLES = [("athanor2027", "Athanor 2027"), ("athanor2026beta2_1", "Athanor 2026 beta 2.1"), ("athanor2026beta2", "Athanor 2026 beta 2"), ("arctic2026beta04", "Arctic 2026 beta 04")]
WLS = [420, 500, 530, 600, 640, 690]; LO, HI = -3.0, 0.5   # log10 of the stored reflectance
plt.rcParams.update({"font.family": "Helvetica", "font.size": 11})
_cm = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(colour.SpectralShape(380, 780, 5)).values; _l = (_cm / _cm.sum(1, keepdims=True))[:65, :2]
from scipy.ndimage import gaussian_filter
UP = 4; _g = ((np.arange(192 * UP) + 0.5) / UP - 0.5) / 191; _W = np.array([0.3127, 0.3290]); _p = su._quad2tri(np.stack(np.meshgrid(_g, _g, indexing="ij"), -1).reshape(-1, 2))
INS = Path(_W + (_l - _W) * SMAX).contains_points(_p).reshape(192 * UP, 192 * UP)   # the locus polygon shrunk toward the D65 white
INS = gaussian_filter(INS.astype(float), 0.5 * UP)[..., None]   # soft edge, about half a table cell
fig, axs = plt.subplots(len(TABLES), len(WLS), figsize=(2.6 * len(WLS), 2.6 * len(TABLES)), gridspec_kw={"wspace": 0.015, "hspace": 0.015, "left": 0, "right": 1, "top": 1, "bottom": 0})
for r, (tid, lab) in enumerate(TABLES):
    T = np.load(V + tid + "_reflectance_xy_tc.npy").astype(float)
    for c, wl in enumerate(WLS):
        img = plt.cm.gray((np.clip(np.log10(np.maximum(T[:, :, (wl - 380) // 5], 1e-12)), LO, HI) - LO) / (HI - LO)).repeat(UP, 0).repeat(UP, 1)
        if not OUTSIDE: img[..., :3] = np.clip(img[..., :3] * INS, 0, 1)
        ax = axs[r, c]; ax.imshow(img, origin="lower", interpolation="nearest")
        ax.set_xticks([]); ax.set_yticks([]); [s.set_visible(False) for s in ax.spines.values()]
        if r == 0: ax.set_title(f"{wl} nm", fontsize=11)
    axs[r, 0].set_ylabel(lab, rotation=0, ha="right", va="center", labelpad=12)
fig.savefig(out, dpi=120, bbox_inches="tight", facecolor="white"); print("wrote", out)
