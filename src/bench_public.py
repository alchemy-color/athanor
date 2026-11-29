"""Independent benchmark: spectra no Alchemy alpha 7 / 8 table was trained on (Munsell UEF, natural UEF, Morimoto natural,
NIST skin; + the SG colours, held out for a7 only). Each spectrum -> its BT.2020 RGB (D65) -> each upsampler exactly as the chain
does it (Hanatos 2025: D55 irradiance table) -> layer exposures of several films under D65 and the user's GE bulb.
Score: rms log2 exposure error (stops), true spectrum vs reconstruction. usage: bench_public.py"""
import os, sys, numpy as np, colour, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, os.environ.get("SPEKTRA_PROJECT", ".") + "/tools")
import arctic_upsampling as AU
from spektrafilm.utils import spectral_upsampling as su
from spektrafilm.utils.fast_interp_lut import apply_lut_cubic_2d
from spektrafilm.profiles.io import load_profile
from spektrafilm.model.illuminants import standard_illuminant
WL = np.arange(380, 781, 5.0); sh = colour.SpectralShape(380, 780, 5)
cm = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(sh).values
D65 = colour.SDS_ILLUMINANTS["D65"].copy().align(sh).values; D55 = np.asarray(standard_illuminant("D55")[:], float)
gt = open((os.environ.get("SPEKTRA_PROJECT", ".") + "/analysis/illuminants/GE_2580 K.txt")).read()
GE = np.interp(WL, [float(h[2:]) for h in gt.split("BEGIN_DATA_FORMAT")[1].split()[2:38]], [float(x) for x in gt.split("BEGIN_DATA")[2].split()[2:38]])
FILMS = ["kodak_portra_400_datasheet", "kodak_gold_200_datasheet", "kodak_vision3_500t", "kodak_vision3_250d_5207", "fujifilm_velvia_50"]
SF = []
for f in FILMS:
    try: SF.append(10 ** np.nan_to_num(np.asarray(load_profile(f).data.log_sensitivity, float), nan=-10))
    except Exception as e: print("skip", f, e)
z = np.load("public/public_spectra.npz"); DATA = {k: z[k] for k in z.files}
exec(open("build_alchemy2026_a8.py").read().split("from colour.characterisation import aces_it")[0].replace("SETS = {", 'SETS = {"SG": "SG/ColorChecker SG_Patch-Reader_2024-02-27_19h42_M0.txt"} or {', 1))
_zi = np.load("public/issa/issa.npz", allow_pickle=True); _IS = np.clip(_zi["spectra"], 0, None); _sub = np.array([f"{a}_{b}" for a, b in _zi["meta"][:, [1, 2]]])
_rng = np.random.default_rng(0); _us = np.unique(_sub); _te = np.isin(_sub, list(set(_rng.choice(_us, len(_us) // 5, replace=False))))
DATA["ISSA test"] = _IS[_te][_rng.choice(_te.sum(), 1000, replace=False)]   # subjects never in alpha 10's training (same split as issa_test.py)
DATA["SG colours"] = CH[:-6] if len(CH) > 6 else CH
M = [x for x in os.environ.get("BENCH", "arctic2026beta04,alchemy2026a8,alchemy2026a9").split(",")]
def recon(m, S):
    X = (S * D65) @ cm / (D65 @ cm)[1]; rgb = colour.XYZ_to_RGB(X, colour.RGB_COLOURSPACES["ITU-R BT.2020"], illuminant=colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"])
    if m == "hanatos2025":
        tc, b = su._rgb_to_tc_b(rgb[None], "ITU-R BT.2020", False, "D55"); return apply_lut_cubic_2d(su.HANATOS2025_SPECTRA_LUT, tc)[0] * b[0][:, None] / D55
    tc, b = su._rgb_to_tc_b(rgb[None], "ITU-R BT.2020", False, "D65"); return apply_lut_cubic_2d(AU.spectra(m), tc)[0] * b[0][:, None]
print(f"{'set':12s} {'n':>5s}  " + "  ".join(f"{m.replace('2026beta04','').replace('alchemy2026','').replace('hanatos2025','hanatos'):>15s}" for m in M) + "   (rms stops, D65 / GE, mean of %d films)" % len(SF))
for name, S in DATA.items():
    S = np.clip(S, 0, None); S = S[(S @ cm[:, 1]) > 0]; row = []
    for m in M:
        R = np.clip(recon(m, S), 0, None); e = []
        for L in (D65, GE):
            err = [np.log2(np.maximum((R * L) @ Sf, 1e-12) / np.maximum((S * L) @ Sf, 1e-12)) for Sf in SF]
            e.append(np.sqrt(np.mean(np.square(err))))
        row.append(f"{e[0]:.3f} / {e[1]:.3f}")
    print(f"{name:12s} {len(S):5d}  " + "  ".join(f"{r:>15s}" for r in row))
