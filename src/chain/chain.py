"""Signal-chain simulator (2026-11-24): chart spectra x Yujiled LED -> (A7M4 footage -> camera matrix -> upsampler ->
implied reflectance relit by the LED) or (true spectra) -> film (profile sensitivities, curves, DIR 1.0) -> negative
spectral transmittance -> scanned with the LED backlight by the A7M4 -> camera-raw density vs the measured scan.
usage: chain.py <film profile> <patches.npz> <frame> [methods...]"""
import os, sys, json, re, numpy as np, colour, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.environ.get("SPEKTRA_PROJECT", ".") + "/tools")
import arctic_upsampling as AU
from spektrafilm.profiles.io import load_profile
from spektrafilm.utils import spectral_upsampling as su
from spektrafilm.utils.fast_interp_lut import apply_lut_cubic_2d
from spektrafilm.model.develop import develop
from spektrafilm.runtime.params_schema import DirCouplersParams, GrainParams
P = os.environ.get("SPEKTRA_PROJECT", ".") + "/"
W = np.arange(380, 781, 5.0)
def cg(path):
    t = open(path, errors="ignore").read(); hdr = t.split("BEGIN_DATA_FORMAT")[1].split("END_DATA_FORMAT")[0].split()
    body = re.split(r"\nBEGIN_DATA\s*\n", t)[1].split("\nEND_DATA")[0].strip().split("\n")
    sc = [(i, float(re.sub(r"\D", "", h))) for i, h in enumerate(hdr) if re.match(r"(SPECTRAL_NM|nm)\d+", h)]
    rows = [r.split() for r in body]; return rows, np.array([w for _, w in sc]), np.array([[float(r[i]) for i, _ in sc] for r in rows])
import os
CHART = os.environ.get("CHART", P + "analysis/charts/ColorChecker_SG_2024-02-27_M0.cgats.txt")
rows, wl, R = cg(CHART)
if not rows[0][0].isdigit(): rows = [[str(i + 1)] + r for i, r in enumerate(rows)]   # name-only files (IT8.7): add an id column
ids = np.array([int(r[0]) for r in rows])
R = np.array([np.interp(W, wl, r) for r in R]); R = R / 100 if R.max() > 2 else R
_, lw, led = cg(P + "analysis/illuminants/Yujiled_D50.cgats.txt"); led = led[0]
LED = np.interp(W, lw, led); LED[W > lw[-1]] = led[-1] * np.exp(-(W[W > lw[-1]] - lw[-1]) / 25.0)   # tail beyond 730 nm decays
SCAN_LIGHT = LED.copy()   # the scan backlight is always the Yujiled
if os.environ.get("SCAN_SPD"):   # 2026-12-01: another measured scan backlight (CGATS emission, e.g. an iPad screen)
    _, _sw, _ss = cg(os.environ["SCAN_SPD"]); SCAN_LIGHT = np.interp(W, _sw, _ss[0]); SCAN_LIGHT = SCAN_LIGHT / SCAN_LIGHT.max() * LED.max()
if os.environ.get("SCENE_SPD"):   # 2026-11-29: a measured scene light (CGATS emission file, e.g. the user's GE 2580 K bulb)
    _, _w, _s = cg(os.environ["SCENE_SPD"]); LED = np.interp(np.arange(380, 781, 5.0), _w, _s[0]); LED = LED / LED.max() * led.max()
elif os.environ.get("SCENE_ILL"):   # charts lit by a CIE illuminant (Gold 200 daylight series: noon sun + clear sky = D55)
    import colour as _c; _il = _c.SDS_ILLUMINANTS[os.environ["SCENE_ILL"]].copy().align(_c.SpectralShape(380, 780, 5)).values; LED = _il / _il.max() * LED.max()
elif os.environ.get("SCENE_K"):   # charts lit by another light (CineStill 800T: tungsten bulbs, modelled as a blackbody)
    import colour as _c; _bb = _c.sd_blackbody(float(os.environ["SCENE_K"]), _c.SpectralShape(380, 780, 5)).values; LED = _bb / _bb.max() * LED.max()
cam = json.load(open(P + "upsampler/Sony_ILCE-7M4_380_780_5.json"))["spectral_data"]["data"]["main"]
SSF = np.array([cam[str(int(w))] for w in W], float)
hdr = open(CHART).read().split("BEGIN_DATA_FORMAT")[1].split("END_DATA_FORMAT")[0].split()
_cm = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(colour.SpectralShape(380, 780, 5)).values; _d50 = colour.SDS_ILLUMINANTS["D50"].copy().align(colour.SpectralShape(380, 780, 5)).values
_XYZ = (R * _d50) @ _cm / (_d50 @ _cm)[1]; lab = colour.XYZ_to_Lab(_XYZ, colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D50"]); C = np.hypot(lab[:, 1], lab[:, 2])   # from the spectra (works for every file)
grey = int(np.argmin(np.where(C < 2, np.abs(lab[:, 0] - 50), 99))); neutral = C < 4
if os.environ.get("NEUTRALS") == "classic6":   # 2026-11-29 user: only the 6 ColorChecker Classic neutrals inside the SG (row 5, E-J), the most reliable greys
    _ids = [r[1] for r in rows]; neutral = np.array([x in ("45", "55", "65", "75", "85", "95") for x in _ids]); assert neutral.sum() == 6, "classic6 needs the SG"; grey = _ids.index("75")
def name(i): c = (i + 9) // 10; r = 11 - (c * 10 - i + 1); return "ABCDEFGHIJKLMN"[c - 1] + str(r)
film, npz, frame = sys.argv[1], sys.argv[2], sys.argv[3]; methods = sys.argv[4:] or ["hanatos2025", "arctic2026beta04", "alchemy2026a4"]
z = np.load(npz, allow_pickle=True); names = list(z["names"])
Dm = z["D"][list(z["frames"]).index(frame)][[names.index(r[1]) for r in rows]] if "chart" in z.files else z["D"][list(z["frames"]).index(frame)][[names.index(name(i)) for i in ids]]
p = load_profile(film); d = p.data
S = np.nan_to_num(10 ** np.asarray(d.log_sensitivity, float), nan=0.0); CD = np.nan_to_num(np.asarray(d.channel_density, float)); BD = np.asarray(d.base_density, float); _ok = np.isfinite(BD); BD = np.interp(W, W[_ok], BD[_ok])   # base gaps (NaN) held at the edge value
dirp = DirCouplersParams(); dirp.amount = float(os.environ.get("DIR", "1.0"));   dirp.diffusion_size_um = 0.0   # DIR env: interlayer sweep (2026-11-25)
if p.is_negative:
    dirp.gamma_samelayer_rgb = (0.336, 0.319, 0.273); dirp.gamma_interlayer_r_to_gb = (0.353, 0.302); dirp.gamma_interlayer_g_to_rb = (0.154, 0.353); dirp.gamma_interlayer_b_to_rg = (0.168, 0.226)
if not p.is_negative and not os.environ.get("DIR"): dirp.amount = 0.0   # 2026-12-01: reversal / print films: no DIR-coupler model (it scrambles positives)
gp = GrainParams(); base_scan = (10 ** -BD * SCAN_LIGHT) @ SSF
def scan(refl, e):
    raw = (refl * LED) @ S; raw = raw / raw[grey] * 0.184          # grey patch = 18 % grey exposure at e = 0
    if os.environ.get("SCENE_NORM") == "ref":   # 2026-11-29: layers balanced for the film's reference light (D55), the scene light's colour reaches the film (tungsten test)
        import colour as _c; _r = _c.sd_blackbody(float(os.environ["REF_K"]), _c.SpectralShape(380, 780, 5)).values if os.environ.get("REF_K") else _c.SDS_ILLUMINANTS[os.environ.get("REF_ILL", "D55")].copy().align(_c.SpectralShape(380, 780, 5)).values   # REF_K: T films (3200 K)
        k = 1.0 / ((refl[grey] * _r) @ S); raw = (refl * LED) @ S * k; raw = raw / raw[grey, 1] * 0.184   # green grey = 18 %
    lr = np.log10(np.maximum(raw, 1e-10)) + e
    dc = develop(lr[None], 1.0, np.asarray(d.log_exposure, float), np.asarray(d.density_curves, float), np.asarray(d.density_curves_layers, float) if d.density_curves_layers is not None else None, dirp, gp, p.info.type, bypass_grain=True)[0]
    T = 10 ** -(dc @ CD.T + BD); globals()['LAST_T'] = T; return -np.log10(((T * SCAN_LIGHT) @ SSF) / base_scan)
def fit_e(refl):
    es = np.linspace(-2, 2, 161); err = [np.abs(scan(refl, e)[neutral] - Dm[neutral]).mean() for e in es]; return es[int(np.argmin(err))]
e = float(os.environ['E_FIX']) if os.environ.get('E_FIX') else fit_e(R); Dt = scan(R, e)   # E_FIX: exposure given (log H offset)
if os.environ.get('DUMP_T'): np.savez(os.environ['DUMP_T'], T=LAST_T, BD=BD, ids=ids, W=W, Dt=Dt, Dm=Dm, e=e)   # 2026-11-30: simulated negative spectra (true-spectra path)
def rep(lab_, Dp):
    r = Dp - Dm; return f"{lab_:22s} neutral rms {np.sqrt((r[neutral]**2).mean(0)).round(3).tolist()}  colour rms {np.sqrt((r[~neutral]**2).mean(0)).round(3).tolist()}  all {np.sqrt((r**2).mean()):.3f}"
print(f"## {film} frame {frame}: exposure offset {e:+.2f} log (fitted on the neutrals); camera-raw density error (D) vs your scan, R/G/B")
print(rep("true spectra", Dt)); print("registration corr %.3f" % np.mean([np.corrcoef(Dm[:, k], Dt[:, k])[0, 1] for k in range(3)]))
# footage: A7M4 raw of the chart under the LED -> white balance on the grey -> 3x3 camera matrix (fitted on all chart spectra) -> BT.2020 linear
cm = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(colour.SpectralShape(380, 780, 5)).values
camraw = (R * LED) @ SSF; camraw = camraw / camraw[grey] * 0.184
XYZ_led = (R * LED) @ cm / (LED @ cm)[1]
xy_led = colour.XYZ_to_xy(LED @ cm); XYZ65 = colour.chromatic_adaptation(XYZ_led, colour.xy_to_XYZ(xy_led), colour.xy_to_XYZ(colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]), method="Von Kries", transform="CAT16")
M = np.linalg.lstsq(camraw, XYZ65, rcond=None)[0]
if os.environ.get("MATRIX_CHART"):   # 2026-11-30: cross-validated matrix, fitted on ANOTHER chart's spectra (same light, camera, white balance)
    _r2, _w2, R2 = cg(os.environ["MATRIX_CHART"]); R2 = np.array([np.interp(W, _w2, r) for r in R2]); R2 = R2 / 100 if R2.max() > 2 else R2
    _l2 = colour.XYZ_to_Lab((R2 * _d50) @ _cm / (_d50 @ _cm)[1], colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D50"]); _g2 = int(np.argmin(np.where(np.hypot(_l2[:, 1], _l2[:, 2]) < 2, np.abs(_l2[:, 0] - 50), 99)))
    _c2 = (R2 * LED) @ SSF; _c2 = _c2 / _c2[_g2] * 0.184; _X2 = colour.chromatic_adaptation((R2 * LED) @ cm / (LED @ cm)[1], colour.xy_to_XYZ(xy_led), colour.xy_to_XYZ(colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]), method="Von Kries", transform="CAT16")
    M = np.linalg.lstsq(_c2, _X2, rcond=None)[0]; print(f"   matrix fitted on {os.path.basename(os.environ['MATRIX_CHART'])} ({len(R2)} patches)")
rgb = colour.XYZ_to_RGB(camraw @ M, colour.RGB_COLOURSPACES["ITU-R BT.2020"], illuminant=colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"])
print(f"   (camera matrix fit dE-free check: grey rgb {np.round(rgb[grey], 3).tolist()})")
for m in methods:
    if m == "hanatos2026":   # the vkdt 2026 table is a reflectance table for D65: T x D65 has the cell's chromaticity (in-locus mean |dxy| 0.005; as an emission table read with D55 it is off by 0.02). Until 2026-12-17 it was read here as an emission table, like the 2025 table.
        tc, b = su._rgb_to_tc_b(rgb[None], "ITU-R BT.2020", False, "D65")
        Rh = apply_lut_cubic_2d(np.load(os.path.dirname(su.__file__).replace("utils", "data/luts/spectral_upsampling") + "/hanatos2026vkdt_irradiance_xy_tc.npy").astype(float), tc)[0] * b[0][:, None]
    elif m == "hanatos2025":
        tc, b = su._rgb_to_tc_b(rgb[None], "ITU-R BT.2020", False, "D55"); spec = apply_lut_cubic_2d(su.HANATOS2025_SPECTRA_LUT, tc)[0] * b[0][:, None]
        from spektrafilm.model.illuminants import standard_illuminant
        Rh = spec / np.asarray(standard_illuminant("D55")[:], float)
    else:
        tc, b = su._rgb_to_tc_b(rgb[None], "ITU-R BT.2020", False, "D65"); Rh = apply_lut_cubic_2d(AU.spectra(m), tc)[0] * b[0][:, None]
    Dp = scan(Rh, e); print(rep(m, Dp), f"| vs true-spectra path rms {np.sqrt(((Dp - Dt)**2)[~neutral].mean()):.3f}")
np.savez(os.environ.get("SPEKTRA_WORK", ".") + "/chain/last.npz", Dm=Dm, Dt=Dt, ids=ids, neutral=neutral)
