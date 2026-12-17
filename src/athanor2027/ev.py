"""Athanor 2027 evaluation kit. Same spectral metric as src/bench_final.py (5 films, per-spectrum mean square log2 exposure
error), on fixed test sets and lights, with paired bootstrap of the rms difference against Arctic 2026 and Hanatos 2026.
usage: ev.py <table.npy | id> [...]      env as env.sh"""
import _env
import os, sys, numpy as np, colour, warnings; warnings.filterwarnings("ignore")
from spektrafilm.utils import spectral_upsampling as su
from spektrafilm.utils.fast_interp_lut import apply_lut_cubic_2d
from spektrafilm.profiles.io import load_profile
from spektrafilm.model.illuminants import standard_illuminant
A27 = os.environ["A27"]; LU = os.environ["SPEKTRA_LUTS"]
WL = np.arange(380, 781, 5.0); sh = colour.SpectralShape(380, 780, 5)
cm = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(sh).values
D65 = colour.SDS_ILLUMINANTS["D65"].copy().align(sh).values; D55 = np.asarray(standard_illuminant("D55")[:], float)
def _cg(path):
    gt = open(path).read(); return np.interp(WL, [float(h[2:]) for h in gt.split("BEGIN_DATA_FORMAT")[1].split()[2:38]], [float(x) for x in gt.split("BEGIN_DATA")[2].split()[2:38]])
GE = _cg(os.environ["GE_SPECTRUM"])
ill = lambda n: np.nan_to_num(colour.SDS_ILLUMINANTS[n].copy().align(sh).values)
LIGHTS = {"D65": D65, "GE": GE, "A": ill("A"), "LED-B4": ill("LED-B4"), "LED-V2": ill("LED-V2"), "FL11": ill("FL11"), "LED-RGB1": ill("LED-RGB1")}
FILMS = ["kodak_portra_400_datasheet", "kodak_gold_200_datasheet", "kodak_vision3_500t", "kodak_vision3_250d_5207", "fujifilm_velvia_50"]
SF = [10 ** np.nan_to_num(np.asarray(load_profile(f).data.log_sensitivity, float), nan=-10) for f in FILMS]
Z = np.load(A27 + "/data27.npz")
def _sgc():
    import re
    t = open(os.environ["SG_FILE"], errors="ignore").read(); hdr = t.split("BEGIN_DATA_FORMAT")[1].split("END_DATA_FORMAT")[0].split()
    body = re.split(r"\nBEGIN_DATA\s*\n", t)[1].split("\nEND_DATA")[0].strip().split("\n")
    cols = [(i, float(re.sub(r"\D", "", h))) for i, h in enumerate(hdr) if re.match(r"(SPECTRAL_NM|nm)\d+", h)]
    R = np.array([[float(r.split()[i]) for i, _ in cols] for r in body]); R = R / 100 if R.max() > 2 else R
    SG = np.array([np.interp(WL, [w for _, w in cols], r) for r in R]); d50 = colour.SDS_ILLUMINANTS["D50"].copy().align(sh).values
    lab = colour.XYZ_to_Lab((SG * d50) @ cm / (d50 @ cm)[1], colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D50"]); return SG[np.hypot(lab[:, 1], lab[:, 2]) >= 4]
def _prep(S): S = np.clip(S, 0, None); return S[(S @ cm[:, 1]) > 0]
TEST = {"issa": _prep(Z["t_issa"]), "nist": _prep(Z["t_skin_nist"]), "munsell": _prep(Z["t_munsell_uef"]), "natural": _prep(Z["t_natural_uef"]),
        "morimoto": _prep(Z["t_natural_morimoto"]), "sg": _prep(_sgc())}
def tcb(S):
    X = (S * D65) @ cm / (D65 @ cm)[1]; rgb = colour.XYZ_to_RGB(X, colour.RGB_COLOURSPACES["ITU-R BT.2020"], illuminant=colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]); return rgb
def recon(T, S, hanatos=False):
    rgb = tcb(S)
    # hanatos: the vkdt 2026 table is a reflectance table for D65: T x D65 has the cell's chromaticity (in-locus mean |dxy| 0.005; as an emission table read with D55 it is off by 0.02). Until 2026-12-17 it was read here as an emission table, like the 2025 table. The flag is kept for callers and no longer changes the reading.
    tc, b = su._rgb_to_tc_b(rgb[None], "ITU-R BT.2020", False, "D65"); return np.clip(apply_lut_cubic_2d(T, tc)[0] * b[0][:, None], 0, None)
def e2(S, R, L):   # per-spectrum mean square log2 exposure error over 5 films x 3 layers
    return np.mean([np.log2(np.maximum((R * L) @ Sf, 1e-12) / np.maximum((S * L) @ Sf, 1e-12)) ** 2 for Sf in SF], axis=(0, 2))
def errs(T, hanatos=False):   # {set: (n_lights, n) per-spectrum squared errors}
    return {k: np.array([e2(S, recon(T, S, hanatos), L) for L in LIGHTS.values()]) for k, S in TEST.items()}
def load(t):
    p = t if os.path.exists(t) else f"{LU}/{t}_reflectance_xy_tc.npy"; return np.load(p).astype(float)
_ref = None
def refs():
    global _ref
    if _ref is None:
        f = A27 + "/ref_errs_v2.npy"   # v2: Hanatos 2026 read as a D65 reflectance table
        if not os.path.exists(f):
            np.save(f, {"arctic": errs(load("arctic2026beta04")), "hanatos": errs(np.load(LU + "/hanatos2026vkdt_irradiance_xy_tc.npy").astype(float), True),
                        "b21": errs(load("athanor2026beta2_1"))}, allow_pickle=True)
        _ref = np.load(f, allow_pickle=True).item()
    return _ref
def paired(a, b, n=2000, seed=1):   # rms(a) - rms(b), 95 % paired bootstrap over spectra
    rb = np.random.default_rng(seed); i = rb.integers(0, len(a), (n, len(a))); d = np.sqrt(a[i].mean(1)) - np.sqrt(b[i].mean(1)); return np.percentile(d, [2.5, 97.5])
def report(E, name="", verbose=True):
    R = refs(); lines = []; fails = 0
    for k in TEST:
        row = f"{k:9s}"
        for li, ln in enumerate(LIGHTS):
            v = np.sqrt(E[k][li].mean()); flag = ""
            for rn in ("arctic", "hanatos"):
                lo, hi = paired(E[k][li], R[rn][k][li], 400)
                if lo > 0: flag += rn[0].upper(); fails += 1
            row += f" {v:.3f}{flag:2s}"
        lines.append(row)
    if verbose:
        print(f"== {name}   (A/H = significantly worse than Arctic / Hanatos, paired bootstrap 95 %)   fails {fails}")
        print("          " + " ".join(f"{l[:7]:7s}" for l in LIGHTS))
        for l in lines: print(l)
    return fails
if __name__ == "__main__":
    R = refs()
    for t in sys.argv[1:]:
        if t in R: report(R[t], t)
        else: report(errs(load(t)), os.path.basename(t))
