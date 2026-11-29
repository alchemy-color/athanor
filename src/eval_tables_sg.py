"""Score reflectance tables on chart patches they were not trained on (default: the SG minus its non-Classic near-neutrals):
Portra 400 (datasheet) layer-exposure error in stops, true vs the table's spectrum at the patch's chromaticity, under D65
and the user's GE bulb. usage: eval_tables_sg.py <table id> [...]"""
import sys, os, re, glob, numpy as np, colour, warnings; warnings.filterwarnings("ignore")
from spektrafilm.utils import spectral_upsampling as su
from spektrafilm.profiles.io import load_profile
from scipy.interpolate import RegularGridInterpolator
exec(open((os.environ.get("SPEKTRA_WORK", ".") + "/upsampler/build_alchemy2026_a8.py")).read().split("from colour.characterisation import aces_it")[0].replace('SETS = {', 'SETS = {"SG": "SG/ColorChecker SG_Patch-Reader_2024-02-27_19h42_M0.txt"} or {', 1))
cm = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(colour.SpectralShape(380, 780, 5)).values
E = colour.SDS_ILLUMINANTS["D65"].copy().align(colour.SpectralShape(380, 780, 5)).values; A = ((E[:, None] * cm) / (E @ cm)[1]).T
pp = load_profile("kodak_portra_400_datasheet"); Sf = 10 ** np.nan_to_num(np.asarray(pp.data.log_sensitivity, float), nan=-10)
gt = open((os.environ.get("SPEKTRA_PROJECT", ".") + "/analysis/illuminants/GE_2580 K.txt")).read()
gw = [float(h[2:]) for h in gt.split("BEGIN_DATA_FORMAT")[1].split()[2:38]]; gv = [float(x) for x in gt.split("BEGIN_DATA")[2].split()[2:38]]; GE = np.interp(WL, gw, gv)
V = os.environ.get("SPEKTRA_LUTS", "luts") + "/"
for tid in sys.argv[1:]:
    p = V + f"{tid}_reflectance_xy_tc.npy"; p = p if os.path.exists(p) else (os.environ.get("SPEKTRA_WORK", ".") + f"/upsampler/{tid}_reflectance_xy_tc.npy")
    T = np.load(p).astype(float); n = T.shape[0]; g = np.linspace(0, 1, n); I = RegularGridInterpolator((g, g), T)
    out = []
    for s in CH:
        s = s / (A @ s).sum(); X = A @ s; xy = X[:2] / X.sum(); tc = np.clip(su._tri2quad(xy[None]), 0, 1)
        r = I(tc)[0]; r = r / (A @ r).sum()
        out.append([np.sqrt((np.log2(((r * L) @ Sf) / ((s * L) @ Sf)) ** 2).mean()) for L in (E, GE)])
    o = np.array(out); print(f"{tid:28s} SG n={len(o)}  D65 rms {np.sqrt((o[:, 0]**2).mean()):.4f} p95 {np.percentile(o[:, 0], 95):.4f}   GE rms {np.sqrt((o[:, 1]**2).mean()):.4f} p95 {np.percentile(o[:, 1], 95):.4f}")
