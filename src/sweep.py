"""Wavelength-sweep check (beta 2.1, after Hanatos' report 2026-11-30): spectral colours at saturation s, xy = W + s (locus(l) - W), table lookup as spektrafilm (cubic, tc), Portra 400 layer log2 exposure.
prints per table and s (0.8-0.995): max |2nd diff| (stops) along l and the wavelengths of the worst spikes.
usage: sweep.py <table id> [...]   (env SPEKTRA_LUTS)"""
import os, sys, numpy as np, colour, warnings; warnings.filterwarnings("ignore")
from spektrafilm.utils import spectral_upsampling as su
from spektrafilm.utils.fast_interp_lut import apply_lut_cubic_2d
from spektrafilm.profiles.io import load_profile
LU = os.environ.get("SPEKTRA_LUTS", "luts")
sh = colour.SpectralShape(380, 780, 5); D65 = colour.SDS_ILLUMINANTS["D65"].copy().align(sh).values
SF = 10 ** np.nan_to_num(np.asarray(load_profile("kodak_portra_400_datasheet").data.log_sensitivity, float), nan=-10)
cmf = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"]
L = np.arange(400, 700.01, 0.25); X = np.array([cmf[l] for l in L]); loc = X[:, :2] / X.sum(1, keepdims=True)
W = np.array([0.31271, 0.32902])
def tab(tid):
    f = f"{LU}/{tid}_reflectance_xy_tc.npy"; return np.load(f).astype(float)
def sweep(T, s):
    xy = W + s * (loc - W); tc = su._tri2quad(xy)
    R = apply_lut_cubic_2d(T, tc[None])[0]
    E = np.log2(np.maximum((R * D65) @ SF, 1e-12)); return E
for tid in sys.argv[1:]:
    T = tab(tid)
    for s in (0.8, 0.9, 0.95, 0.98, 0.995):
        E = sweep(T, s); d2 = np.abs(np.diff(E, 2, axis=0)).max(1)
        worst = L[1:-1][np.argsort(d2)[-4:]][::-1]
        print(f"{tid:22s} s {s:5.3f}  max|d2| {d2.max():.3f}  p99 {np.percentile(d2, 99):.4f}  at {worst.tolist()}")
