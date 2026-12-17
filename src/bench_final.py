"""Benchmark: Athanor 2026 beta 1 vs Hanatos 2026 (vkdt) vs Arctic 2026 (beta 04) on measured reflectance spectra.
Each spectrum -> its linear BT.2020 RGB under D65 -> each upsampler as spektrafilm uses it (Hanatos: emission table read
as a reflectance table under D65, like Arctic / Athanor; see recon) -> layer exposures of 5 films (Portra 400,
Gold 200 [datasheet builds], Vision3 500T, Vision3 250D, Velvia 50) under D65 and under a measured 2,580 K tungsten bulb.
Error: rms over spectra, films and layers of log2(exposure_reconstructed / exposure_true), in stops. 95 % intervals:
bootstrap over spectra (1,000 resamples). usage: bench_final.py  (env: SPEKTRA_WORK, SPEKTRA_LUTS, GE_SPECTRUM;
BENCH_LIGHTS: comma list of lights, default "D65,GE"; other names are CIE illuminants from colour, e.g. LED-RGB1, FL11)"""
import os, sys, numpy as np, colour, warnings; warnings.filterwarnings("ignore")
from spektrafilm.utils import spectral_upsampling as su
from spektrafilm.utils.fast_interp_lut import apply_lut_cubic_2d
from spektrafilm.profiles.io import load_profile
from spektrafilm.model.illuminants import standard_illuminant
WK = os.environ.get("SPEKTRA_WORK", "."); LU = os.environ.get("SPEKTRA_LUTS", "luts")
WL = np.arange(380, 781, 5.0); sh = colour.SpectralShape(380, 780, 5)
cm = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(sh).values
D65 = colour.SDS_ILLUMINANTS["D65"].copy().align(sh).values; D55 = np.asarray(standard_illuminant("D55")[:], float)
gt = open(os.environ.get("GE_SPECTRUM", "data/illuminants/GE_tungsten_2580K.cgats.txt")).read()
GE = np.interp(WL, [float(h[2:]) for h in gt.split("BEGIN_DATA_FORMAT")[1].split()[2:38]], [float(x) for x in gt.split("BEGIN_DATA")[2].split()[2:38]])
SF = [10 ** np.nan_to_num(np.asarray(load_profile(f).data.log_sensitivity, float), nan=-10) for f in
      ["kodak_portra_400_datasheet", "kodak_gold_200_datasheet", "kodak_vision3_500t", "kodak_vision3_250d_5207", "fujifilm_velvia_50"]]
T = {"Hanatos 2026": np.load(LU + "/hanatos2026vkdt_irradiance_xy_tc.npy").astype(float), "Arctic 2026": np.load(LU + "/arctic2026beta04_reflectance_xy_tc.npy").astype(float),
     "Athanor 2026 beta 1": np.load(LU + "/athanor2026beta1_reflectance_xy_tc.npy").astype(float)}
if os.path.exists(LU + "/athanor2026beta2_reflectance_xy_tc.npy"): T["Athanor 2026 beta 2"] = np.load(LU + "/athanor2026beta2_reflectance_xy_tc.npy").astype(float)
for _e in [x for x in os.environ.get("BENCH_TABLES", "").split(",") if x]: T[_e] = np.load(LU + f"/{_e}_reflectance_xy_tc.npy").astype(float)
if os.environ.get("BENCH_ONLY"): T = {k: v for k, v in T.items() if k in os.environ["BENCH_ONLY"].split(",")}
def recon(name, S):
    X = (S * D65) @ cm / (D65 @ cm)[1]; rgb = colour.XYZ_to_RGB(X, colour.RGB_COLOURSPACES["ITU-R BT.2020"], illuminant=colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"])
    # Hanatos 2026: the vkdt 2026 table is a reflectance table for D65: T x D65 has the cell's chromaticity (in-locus mean |dxy| 0.005; as an emission table read with D55 it is off by 0.02). Until 2026-12-18 it was read here as an emission table, like the 2025 table.
    tc, b = su._rgb_to_tc_b(rgb[None], "ITU-R BT.2020", False, "D65"); return apply_lut_cubic_2d(T[name], tc)[0] * b[0][:, None]
def per_spectrum_sq(S, R, L):
    return np.mean([np.log2(np.maximum((R * L) @ Sf, 1e-12) / np.maximum((S * L) @ Sf, 1e-12)) ** 2 for Sf in SF], axis=(0, 2))
z = np.load(WK + "/upsampler/public/public_spectra.npz"); zi = np.load(WK + "/upsampler/public/issa/issa.npz", allow_pickle=True)
IS = np.clip(zi["spectra"], 0, None); sub = np.array([f"{a}_{b}" for a, b in zi["meta"][:, [1, 2]]]); rng = np.random.default_rng(0)
us = np.unique(sub); te = np.isin(sub, list(set(rng.choice(us, len(us) // 5, replace=False))))
def cgats(path):
    import re
    t = open(path, errors="ignore").read(); hdr = t.split("BEGIN_DATA_FORMAT")[1].split("END_DATA_FORMAT")[0].split()
    body = re.split(r"\nBEGIN_DATA\s*\n", t)[1].split("\nEND_DATA")[0].strip().split("\n")
    cols = [(i, float(re.sub(r"\D", "", h))) for i, h in enumerate(hdr) if re.match(r"(SPECTRAL_NM|nm)\d+", h)]
    R = np.array([[float(r.split()[i]) for i, _ in cols] for r in body]); R = R / 100 if R.max() > 2 else R
    return np.array([np.interp(WL, [w for _, w in cols], r) for r in R])
SG = cgats(os.environ.get("SG_FILE", "data/charts/ColorChecker_SG_i1Pro3_M0.cgats.txt"))
_d50 = colour.SDS_ILLUMINANTS["D50"].copy().align(sh).values; _lab = colour.XYZ_to_Lab((SG * _d50) @ cm / (_d50 @ cm)[1], colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D50"])
SGc = SG[np.hypot(_lab[:, 1], _lab[:, 2]) >= 4]   # chromatic patches only
DATA = [("ISSA skin, held-out subjects", IS[te][rng.choice(te.sum(), 1000, replace=False)], "no"), ("NIST skin", z["skin_nist"], "yes"),
        ("Munsell (UEF)", z["munsell_uef"], "no"), ("Natural objects (UEF)", z["natural_uef"], "no"), ("Natural objects (Morimoto)", z["natural_morimoto"], "yes"),
        ("ColorChecker SG colours", SGc, "yes")]
_LN = os.environ.get("BENCH_LIGHTS", "D65,GE").split(",")
LIGHTS = [D65 if n == "D65" else GE if n == "GE" else np.nan_to_num(colour.SDS_ILLUMINANTS[n].copy().align(sh).values) for n in _LN]
rb = np.random.default_rng(1); rows = []
print("lights: " + " / ".join(_LN))
print("| Spectra | n | in Athanor training | " + " | ".join(T) + " |")
for name, S, intr in DATA:
    S = np.clip(S, 0, None); S = S[(S @ cm[:, 1]) > 0]; cells = []
    for m in T:
        R = np.clip(recon(m, S), 0, None); vals = []
        for L in LIGHTS:
            e2 = per_spectrum_sq(S, R, L); bs = [np.sqrt(e2[rb.integers(0, len(e2), len(e2))].mean()) for _ in range(1000)]
            vals.append((np.sqrt(e2.mean()), *np.percentile(bs, [2.5, 97.5])))
        cells.append(vals)
    rows.append((name, len(S), intr, cells))
    print(f"| {name} | {len(S)} | {intr} | " + " | ".join(f"{c[0][0]:.3f} [{c[0][1]:.3f}-{c[0][2]:.3f}] / " + " / ".join(f"{v[0]:.3f}" for v in c[1:]) for c in cells) + " |", flush=True)
np.save(os.environ.get("BENCH_OUT", "bench_final.npy"), np.array(rows, dtype=object), allow_pickle=True)
