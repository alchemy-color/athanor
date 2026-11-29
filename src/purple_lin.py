"""Purple-region roughness (linear exposure share, 2nd difference p95, e-3) and accuracy on saturated Munsell purples. usage: purple_lin.py <id> [...]"""
import os
import sys, numpy as np, colour, warnings; warnings.filterwarnings("ignore")
from spektrafilm.utils import spectral_upsampling as su
from spektrafilm.profiles.io import load_profile
from spektrafilm.utils.fast_interp_lut import apply_lut_cubic_2d
from matplotlib.path import Path
sys.path.insert(0, os.environ.get("SPEKTRA_PROJECT", ".") + "/tools"); import arctic_upsampling as AU
Sf = 10 ** np.nan_to_num(np.asarray(load_profile("kodak_portra_400_datasheet").data.log_sensitivity, float), nan=-10)
sh = colour.SpectralShape(380, 780, 5); D65 = colour.SDS_ILLUMINANTS["D65"].copy().align(sh).values; cm = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(sh).values
V = os.environ.get("SPEKTRA_LUTS", "luts") + "/"
n = 192; g = np.linspace(0, 1, n); xy = su._quad2tri(np.stack(np.meshgrid(g, g, indexing="ij"), -1).reshape(-1, 2)).reshape(n, n, 2)
inside = Path(cm[:, :2] / cm.sum(1, keepdims=True)).contains_points(xy.reshape(-1, 2)).reshape(n, n)
pu = inside & (xy[..., 1] < 0.25) & (xy[..., 0] > 0.18) & (xy[..., 0] < 0.55); m = pu & np.roll(pu, 1, 0) & np.roll(pu, -1, 0) & np.roll(pu, 1, 1) & np.roll(pu, -1, 1)
z = np.load(os.environ.get("SPEKTRA_WORK", ".") + "/upsampler/public/public_spectra.npz"); S = z["munsell_uef"]; X = (S * D65) @ cm
Lab = colour.XYZ_to_Lab(X / (D65 @ cm)[1], colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]); h = np.degrees(np.arctan2(Lab[:, 2], Lab[:, 1])) % 360; sel = ((h > 290) | (h < 10)) & (np.hypot(Lab[:, 1], Lab[:, 2]) > 30)
for k in sys.argv[1:]:
    T = np.load(V + f"{k}_reflectance_xy_tc.npy").astype(float); E = np.einsum("ijl,lk->ijk", T * D65, Sf); r = E / np.maximum(E.sum(-1, keepdims=True), 1e-12)
    d2 = np.zeros((n, n)); d2[1:-1, 1:-1] = np.maximum(np.abs(r[2:, 1:-1] - 2 * r[1:-1, 1:-1] + r[:-2, 1:-1]).max(-1), np.abs(r[1:-1, 2:] - 2 * r[1:-1, 1:-1] + r[1:-1, :-2]).max(-1))
    rgb = colour.XYZ_to_RGB(X[sel] / (D65 @ cm)[1], colour.RGB_COLOURSPACES["ITU-R BT.2020"], illuminant=colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"])
    tc, b = su._rgb_to_tc_b(rgb[None], "ITU-R BT.2020", False, "D65"); R = apply_lut_cubic_2d(AU.spectra(k), tc)[0] * b[0][:, None]
    err = np.log2(np.maximum((R * D65) @ Sf, 1e-12) / np.maximum((S[sel] * D65) @ Sf, 1e-12))
    print(f"{k:20s} purple roughness p95 {np.percentile(d2[m], 95)*1000:5.1f} e-3 | saturated Munsell purples rms {np.sqrt((err**2).mean()):.3f} stops")
